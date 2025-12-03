"""
Instagram username extractor and normalizer.
Handles deduplication, validation, and consolidation of discovered usernames.
"""

import re
import logging
from typing import List, Dict, Set, Optional, Any

logger = logging.getLogger(__name__)


class UsernameExtractor:
    """Extracts, validates, and consolidates Instagram usernames."""
    
    RESERVED_USERNAMES = {
        'instagram', 'facebook', 'meta', 'whatsapp', 'messenger',
        'explore', 'reels', 'stories', 'shop', 'about', 'help',
        'privacy', 'terms', 'press', 'api', 'blog', 'jobs',
    }
    
    def __init__(self):
        """Initialize the username extractor."""
        self.processed_usernames: Dict[str, Dict] = {}
    
    def deduplicate(self, usernames: List[Dict]) -> List[Dict]:
        """
        Deduplicate usernames by consolidating information from multiple sources.
        
        Args:
            usernames: List of username dictionaries from various sources
            
        Returns:
            Deduplicated list with consolidated information
        """
        consolidated: Dict[str, Dict[str, Any]] = {}
        
        for entry in usernames:
            username = entry.get("instagram_username", "").lower().strip()
            if not username or not self._is_valid_username(username):
                continue
            
            if username not in consolidated:
                consolidated[username] = {
                    "instagram_username": username,
                    "profile_url": f"https://www.instagram.com/{username}/",
                    "source_types": set(),
                    "source_urls": [],
                    "mention_count": 0,
                    "relevance_score": 0.0
                }
            
            record = consolidated[username]
            
            source_type = entry.get("source_type", "other")
            record["source_types"].add(source_type)
            
            source_url = entry.get("source_url_or_id")
            if source_url and source_url not in record["source_urls"]:
                record["source_urls"].append(source_url)
            
            record["mention_count"] += entry.get("mention_count", 1)
            
            if entry.get("relevance_score", 0) > record["relevance_score"]:
                record["relevance_score"] = entry.get("relevance_score", 0)
        
        results = []
        for username, data in consolidated.items():
            source_types: Set[str] = data["source_types"]
            source_urls: List[str] = data["source_urls"]
            results.append({
                "instagram_username": data["instagram_username"],
                "profile_url": data["profile_url"],
                "source_type": self._get_primary_source_type(source_types),
                "source_url_or_id": source_urls[0] if source_urls else None,
                "mention_count": data["mention_count"],
                "relevance_score": data["relevance_score"],
                "source_count": len(source_urls)
            })
        
        logger.info(f"Deduplicated {len(usernames)} entries to {len(results)} unique usernames")
        return results
    
    def _get_primary_source_type(self, source_types: Set[str]) -> str:
        """Determine the primary source type from a set of sources."""
        priority = ["graph_api", "third_party_api", "search_engine", "other"]
        for source in priority:
            if source in source_types:
                return source
        return "other"
    
    def _is_valid_username(self, username: str) -> bool:
        """Validate an Instagram username."""
        if not username:
            return False
        
        if username.lower() in self.RESERVED_USERNAMES:
            return False
        
        if len(username) < 2 or len(username) > 30:
            return False
        
        if not re.match(r'^[a-zA-Z0-9_\.]+$', username):
            return False
        
        if username.startswith('.') or username.endswith('.'):
            return False
        
        if '..' in username:
            return False
        
        if username.isdigit():
            return False
        
        return True
    
    def filter_by_relevance(
        self,
        usernames: List[Dict],
        keyword: str,
        min_score: float = 0.0
    ) -> List[Dict]:
        """
        Filter usernames by relevance score.
        
        Args:
            usernames: List of username dictionaries
            keyword: Original search keyword for context
            min_score: Minimum relevance score threshold
            
        Returns:
            Filtered list of usernames
        """
        filtered = [
            u for u in usernames
            if u.get("relevance_score", 0) >= min_score
        ]
        
        logger.debug(f"Filtered to {len(filtered)} usernames with score >= {min_score}")
        return filtered
    
    def select_top_usernames(
        self,
        usernames: List[Dict],
        target_count: int = 50,
        min_count: int = 30
    ) -> List[Dict]:
        """
        Select top usernames by relevance score.
        
        Args:
            usernames: List of username dictionaries
            target_count: Target number of usernames to return
            min_count: Minimum acceptable count
            
        Returns:
            Top usernames sorted by relevance
        """
        sorted_usernames = sorted(
            usernames,
            key=lambda x: (x.get("relevance_score", 0), x.get("mention_count", 0)),
            reverse=True
        )
        
        selected = sorted_usernames[:target_count]
        
        logger.info(f"Selected top {len(selected)} usernames (target: {target_count})")
        return selected
    
    def extract_from_text(self, text: str, source_url: Optional[str] = None) -> List[Dict]:
        """
        Extract Instagram usernames from raw text.
        
        Args:
            text: Text content to search
            source_url: Optional source URL for attribution
            
        Returns:
            List of extracted username dictionaries
        """
        patterns = [
            r'instagram\.com/([a-zA-Z0-9_\.]{1,30})',
            r'@([a-zA-Z0-9_\.]{2,30})',
            r'IG:\s*@?([a-zA-Z0-9_\.]{2,30})',
            r'Instagram:\s*@?([a-zA-Z0-9_\.]{2,30})',
        ]
        
        found: Set[str] = set()
        results: List[Dict] = []
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                username = match.lower().strip().strip('.')
                if username not in found and self._is_valid_username(username):
                    found.add(username)
                    results.append({
                        "instagram_username": username,
                        "profile_url": f"https://www.instagram.com/{username}/",
                        "source_type": "other",
                        "source_url_or_id": source_url,
                        "relevance_score": 0.0
                    })
        
        return results
