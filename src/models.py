"""
Database models for the Instagram Username Discovery Agent.
Defines SQLAlchemy models for storing discovered Instagram profiles.
"""

from datetime import datetime
from sqlalchemy import (
    Column, String, Float, DateTime, Integer, Text, 
    create_engine, Index, UniqueConstraint
)
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.sql import func

Base = declarative_base()


class DiscoveredProfile(Base):
    """Model for storing discovered Instagram profiles."""
    
    __tablename__ = "discovered_profiles"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    keyword = Column(String(500), nullable=False, index=True)
    instagram_username = Column(String(255), nullable=False, index=True)
    profile_url = Column(String(500), nullable=False)
    source_type = Column(String(50), nullable=False)
    source_url_or_id = Column(Text, nullable=True)
    relevance_score = Column(Float, default=0.0)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    __table_args__ = (
        UniqueConstraint('keyword', 'instagram_username', name='uq_keyword_username'),
        Index('ix_keyword_score', 'keyword', 'relevance_score'),
    )
    
    def __repr__(self):
        return f"<DiscoveredProfile(username={self.instagram_username}, keyword={self.keyword})>"
    
    def to_dict(self):
        """Convert model to dictionary for CSV export."""
        return {
            "keyword": self.keyword,
            "instagram_username": self.instagram_username,
            "profile_url": self.profile_url,
            "source_type": self.source_type,
            "source_url_or_id": self.source_url_or_id,
            "relevance_score": self.relevance_score,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


class ProcessingLog(Base):
    """Model for tracking keyword processing status."""
    
    __tablename__ = "processing_logs"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    keyword = Column(String(500), nullable=False, unique=True, index=True)
    status = Column(String(50), default="pending")
    usernames_found = Column(Integer, default=0)
    sources_used = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<ProcessingLog(keyword={self.keyword}, status={self.status})>"


def init_database(database_url: str):
    """Initialize database connection and create tables."""
    engine = create_engine(database_url, pool_pre_ping=True)
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    return engine, Session
