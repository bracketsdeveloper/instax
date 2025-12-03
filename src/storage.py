"""
Storage layer for the Instagram Username Discovery Agent.
Handles database operations and CSV export functionality.
"""

import os
import logging
from datetime import datetime
from typing import List, Dict, Optional
import pandas as pd
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from .models import DiscoveredProfile, ProcessingLog, init_database, Base
from .config import settings

logger = logging.getLogger(__name__)


class StorageManager:
    """Manages database and CSV storage operations."""
    
    def __init__(self, database_url: Optional[str] = None):
        """Initialize storage manager with database connection."""
        self.database_url = database_url or settings.database_url
        self.engine, self.SessionLocal = init_database(self.database_url)
        logger.info("Storage manager initialized successfully")
    
    def get_session(self) -> Session:
        """Get a new database session."""
        return self.SessionLocal()
    
    def save_profiles(self, profiles: List[Dict], keyword: str) -> int:
        """
        Save discovered profiles to the database.
        Uses upsert to handle duplicates gracefully.
        
        Args:
            profiles: List of profile dictionaries
            keyword: The keyword these profiles were discovered for
            
        Returns:
            Number of profiles saved/updated
        """
        if not profiles:
            return 0
        
        session = self.get_session()
        saved_count = 0
        
        try:
            for profile in profiles:
                stmt = insert(DiscoveredProfile).values(
                    keyword=keyword,
                    instagram_username=profile["instagram_username"],
                    profile_url=profile["profile_url"],
                    source_type=profile.get("source_type", "other"),
                    source_url_or_id=profile.get("source_url_or_id"),
                    relevance_score=profile.get("relevance_score", 0.0),
                    created_at=datetime.utcnow()
                ).on_conflict_do_update(
                    constraint='uq_keyword_username',
                    set_={
                        'relevance_score': profile.get("relevance_score", 0.0),
                        'source_type': profile.get("source_type", "other"),
                        'source_url_or_id': profile.get("source_url_or_id")
                    }
                )
                session.execute(stmt)
                saved_count += 1
            
            session.commit()
            logger.info(f"Saved {saved_count} profiles for keyword: {keyword}")
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error saving profiles: {e}")
            raise
        finally:
            session.close()
        
        return saved_count
    
    def get_profiles_by_keyword(self, keyword: str) -> List[DiscoveredProfile]:
        """Get all profiles for a specific keyword."""
        session = self.get_session()
        try:
            profiles = session.query(DiscoveredProfile).filter(
                DiscoveredProfile.keyword == keyword
            ).order_by(DiscoveredProfile.relevance_score.desc()).all()
            return profiles
        finally:
            session.close()
    
    def get_all_profiles(self) -> List[DiscoveredProfile]:
        """Get all discovered profiles."""
        session = self.get_session()
        try:
            return session.query(DiscoveredProfile).order_by(
                DiscoveredProfile.keyword,
                DiscoveredProfile.relevance_score.desc()
            ).all()
        finally:
            session.close()
    
    def update_processing_log(
        self,
        keyword: str,
        status: str,
        usernames_found: int = 0,
        sources_used: Optional[str] = None,
        error_message: Optional[str] = None
    ):
        """Update processing log for a keyword."""
        session = self.get_session()
        try:
            log = session.query(ProcessingLog).filter(
                ProcessingLog.keyword == keyword
            ).first()
            
            if not log:
                log = ProcessingLog(keyword=keyword)
                session.add(log)
            
            log.status = status
            log.usernames_found = usernames_found
            log.sources_used = sources_used
            log.error_message = error_message
            
            if status == "processing":
                log.started_at = datetime.utcnow()
            elif status in ["completed", "failed"]:
                log.completed_at = datetime.utcnow()
            
            session.commit()
            
        except Exception as e:
            session.rollback()
            logger.error(f"Error updating processing log: {e}")
        finally:
            session.close()
    
    def get_pending_keywords(self, keywords: List[str]) -> List[str]:
        """Get keywords that haven't been processed yet."""
        session = self.get_session()
        try:
            completed = session.query(ProcessingLog.keyword).filter(
                ProcessingLog.status == "completed"
            ).all()
            completed_set = {k[0] for k in completed}
            return [k for k in keywords if k not in completed_set]
        finally:
            session.close()
    
    def export_to_csv(self, output_path: Optional[str] = None) -> str:
        """
        Export all discovered profiles to CSV.
        
        Args:
            output_path: Optional custom output path
            
        Returns:
            Path to the exported CSV file
        """
        output_path = output_path or settings.output_csv_path
        
        profiles = self.get_all_profiles()
        
        if not profiles:
            logger.warning("No profiles to export")
            df = pd.DataFrame(columns=[
                "keyword", "instagram_username", "profile_url",
                "source_type", "source_url_or_id", "relevance_score", "created_at"
            ])
        else:
            data = [p.to_dict() for p in profiles]
            df = pd.DataFrame(data)
        
        df.to_csv(output_path, index=False)
        logger.info(f"Exported {len(profiles)} profiles to {output_path}")
        
        return output_path
    
    def get_stats(self) -> Dict:
        """Get statistics about discovered profiles."""
        session = self.get_session()
        try:
            total_profiles = session.query(DiscoveredProfile).count()
            unique_usernames = session.query(
                DiscoveredProfile.instagram_username
            ).distinct().count()
            keywords_processed = session.query(ProcessingLog).filter(
                ProcessingLog.status == "completed"
            ).count()
            
            return {
                "total_profiles": total_profiles,
                "unique_usernames": unique_usernames,
                "keywords_processed": keywords_processed
            }
        finally:
            session.close()
