"""
Web page fetcher and parser for the Instagram Username Discovery Agent.
Fetches and parses web pages to extract Instagram profile references.
"""

import re
import logging
import time
from typing import List, Dict, Optional, Tuple
from urllib.parse import urlparse, urljoin

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from .config import settings

logger = logging.getLogger(__name__)


class WebFetcher:
    """Fetches and parses web pages for Instagram profile extraction."""
    
    INSTAGRAM_PATTERNS = [
        r'(?:https?://)?(?:www\.)?instagram\.com/([a-zA-Z0-9_\.]{1,30})/?(?:\?|$|"|\s|\'|<)',
        r'@([a-zA-Z0-9_\.]{1,30})(?:\s|$|"|\'|,|\.(?!\w))',
        r'instagram\.com/([a-zA-Z0-9_\.]{1,30})',
        r'ig:\s*@?([a-zA-Z0-9_\.]{1,30})',
        r'insta:\s*@?([a-zA-Z0-9_\.]{1,30})',
    ]
    
    EXCLUDED_USERNAMES = {
        'p', 'reel', 'reels', 'stories', 'explore', 'accounts',
        'about', 'legal', 'privacy', 'terms', 'help', 'api',
        'developer', 'blog', 'press', 'jobs', 'branded', 'content',
        'directory', 'locations', 'hashtags', 'profiles', 'tags',
        'login', 'signup', 'create', 'accounts', 'challenge',
        'direct', 'inbox', 'activity', 'settings', 'edit',
        'static', 'images', 'css', 'js', 'javascript', 'assets',
    }
    
    def __init__(self):
        """Initialize the web fetcher with HTTP client."""
        self.client = httpx.Client(
            timeout=30.0,
            follow_redirects=True,
            headers={
                "User-Agent": "Mozilla/5.0 (compatible; InstagramDiscoveryBot/1.0; +http://example.com/bot)"
            }
        )
        self.request_count = 0
        self.last_request_time = 0
    
    def __del__(self):
        """Cleanup HTTP client."""
        if hasattr(self, 'client'):
            self.client.close()
    
    def _rate_limit(self):
        """Apply rate limiting between requests."""
        elapsed = time.time() - self.last_request_time
        if elapsed < settings.request_delay_seconds:
            time.sleep(settings.request_delay_seconds - elapsed)
        self.last_request_time = time.time()
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((httpx.TimeoutException, httpx.NetworkError))
    )
    def fetch_page(self, url: str) -> Optional[str]:
        """
        Fetch a web page content.
        
        Args:
            url: URL to fetch
            
        Returns:
            Page content as string, or None if failed
        """
        self._rate_limit()
        
        try:
            if 'instagram.com' in url.lower():
                logger.debug(f"Skipping direct Instagram URL: {url}")
                return None
            
            response = self.client.get(url)
            response.raise_for_status()
            self.request_count += 1
            
            content_type = response.headers.get('content-type', '')
            if 'text/html' not in content_type and 'text/plain' not in content_type:
                logger.debug(f"Skipping non-HTML content: {url}")
                return None
            
            return response.text
            
        except httpx.HTTPStatusError as e:
            logger.warning(f"HTTP error fetching {url}: {e.response.status_code}")
            return None
        except Exception as e:
            logger.warning(f"Error fetching {url}: {e}")
            return None
    
    def extract_instagram_usernames(self, content: str, source_url: str) -> List[Dict]:
        """
        Extract Instagram usernames from page content.
        
        Args:
            content: HTML/text content of the page
            source_url: URL of the source page
            
        Returns:
            List of dictionaries with username info
        """
        if not content:
            return []
        
        found_usernames = {}
        
        for pattern in self.INSTAGRAM_PATTERNS:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                username = self._normalize_username(match)
                if username and self._is_valid_username(username):
                    if username not in found_usernames:
                        found_usernames[username] = {
                            "instagram_username": username,
                            "profile_url": f"https://www.instagram.com/{username}/",
                            "source_type": "search_engine",
                            "source_url_or_id": source_url,
                            "mention_count": 1
                        }
                    else:
                        found_usernames[username]["mention_count"] += 1
        
        results = list(found_usernames.values())
        logger.debug(f"Extracted {len(results)} usernames from {source_url}")
        
        return results
    
    def _normalize_username(self, username: str) -> Optional[str]:
        """Normalize an Instagram username."""
        if not username:
            return None
        
        username = username.strip().lower()
        username = username.lstrip('@')
        username = re.sub(r'[^\w\.]', '', username)
        username = username.strip('.')
        
        if len(username) < 1 or len(username) > 30:
            return None
        
        return username
    
    def _is_valid_username(self, username: str) -> bool:
        """Check if a username appears to be a valid Instagram username."""
        if not username:
            return False
        
        if username.lower() in self.EXCLUDED_USERNAMES:
            return False
        
        if not re.match(r'^[a-zA-Z0-9_\.]+$', username):
            return False
        
        if len(username) < 2:
            return False
        
        if username.startswith('.') or username.endswith('.'):
            return False
        
        if '..' in username:
            return False
        
        return True
    
    def fetch_and_extract(self, url: str, mock_content: Optional[str] = None) -> List[Dict]:
        """
        Fetch a page and extract Instagram usernames.
        
        Args:
            url: URL to process
            mock_content: Optional mock content for testing
            
        Returns:
            List of extracted username dictionaries
        """
        if mock_content:
            return self.extract_instagram_usernames(mock_content, url)
        
        content = self.fetch_page(url)
        if content:
            return self.extract_instagram_usernames(content, url)
        return []
    
    def process_urls(self, urls: List[str]) -> List[Dict]:
        """
        Process multiple URLs and extract all Instagram usernames.
        
        Args:
            urls: List of URLs to process
            
        Returns:
            Combined list of all extracted usernames
        """
        all_usernames = []
        
        for url in urls:
            try:
                usernames = self.fetch_and_extract(url)
                all_usernames.extend(usernames)
            except Exception as e:
                logger.warning(f"Error processing URL {url}: {e}")
                continue
        
        logger.info(f"Processed {len(urls)} URLs, found {len(all_usernames)} username mentions")
        return all_usernames
