"""
Search API integration for the Instagram Username Discovery Agent.
Provides interface to SerpAPI for web searches.
"""

import logging
import time
from typing import List, Dict, Optional
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from .config import settings

logger = logging.getLogger(__name__)


class SearchAPIError(Exception):
    """Custom exception for Search API errors."""
    pass


class SearchAPIClient:
    """Client for interacting with SerpAPI or similar search APIs."""
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize the search API client.
        
        Args:
            api_key: SerpAPI key, defaults to settings
        """
        self.api_key = api_key or settings.serpapi_key
        self.request_count = 0
        self.last_request_time = 0
        
        if self.api_key:
            try:
                from serpapi import GoogleSearch
                self.GoogleSearch = GoogleSearch
                self.enabled = True
                logger.info("SerpAPI client initialized successfully")
            except ImportError:
                logger.warning("SerpAPI package not installed, using mock mode")
                self.enabled = False
        else:
            logger.warning("No SerpAPI key provided, using mock mode")
            self.enabled = False
    
    def _rate_limit(self):
        """Apply rate limiting between requests."""
        elapsed = time.time() - self.last_request_time
        if elapsed < settings.request_delay_seconds:
            time.sleep(settings.request_delay_seconds - elapsed)
        self.last_request_time = time.time()
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(SearchAPIError)
    )
    def search(
        self,
        query: str,
        num_results: int = 20
    ) -> List[Dict]:
        """
        Perform a search query and return results.
        
        Args:
            query: Search query string
            num_results: Number of results to request
            
        Returns:
            List of search result dictionaries with 'link', 'title', 'snippet'
        """
        self._rate_limit()
        
        if not self.enabled:
            return self._mock_search(query, num_results)
        
        try:
            params = {
                "q": query,
                "api_key": self.api_key,
                "num": min(num_results, 100),
                "engine": "google"
            }
            
            search = self.GoogleSearch(params)
            results = search.get_dict()
            
            self.request_count += 1
            
            organic_results = results.get("organic_results", [])
            
            formatted_results = []
            for i, result in enumerate(organic_results[:num_results]):
                formatted_results.append({
                    "link": result.get("link", ""),
                    "title": result.get("title", ""),
                    "snippet": result.get("snippet", ""),
                    "position": i + 1
                })
            
            logger.debug(f"Search returned {len(formatted_results)} results for: {query}")
            return formatted_results
            
        except Exception as e:
            logger.error(f"Search API error for query '{query}': {e}")
            raise SearchAPIError(f"Search failed: {e}")
    
    def _mock_search(self, query: str, num_results: int) -> List[Dict]:
        """
        Return mock search results when API is not available.
        Returns mock data with embedded Instagram usernames for testing.
        """
        logger.info(f"Using mock search for: {query}")
        
        keyword_hash = abs(hash(query)) % 1000
        
        mock_results = [
            {
                "link": f"mock://artists-list-{keyword_hash}",
                "title": f"Top Instagram Artists - {query}",
                "snippet": f"Best {query} on Instagram: @artist_{keyword_hash}_one @creator_{keyword_hash}_two instagram.com/performer_{keyword_hash}",
                "position": 1,
                "mock_content": f"""
                    <html><body>
                    <h1>Top {query} Instagram Profiles</h1>
                    <p>Follow these amazing creators:</p>
                    <ul>
                        <li>@artist_{keyword_hash}_alpha - Amazing {query}</li>
                        <li>@creator_{keyword_hash}_beta - Professional {query}</li>
                        <li>https://instagram.com/star_{keyword_hash}_one</li>
                        <li>https://www.instagram.com/talent_{keyword_hash}_two/</li>
                        <li>IG: @insta_{keyword_hash}_gamma</li>
                    </ul>
                    </body></html>
                """
            },
            {
                "link": f"mock://influencer-directory-{keyword_hash}",
                "title": f"Instagram Influencers: {query}",
                "snippet": f"Complete list of {query} profiles: instagram.com/pro_{keyword_hash}_one @master_{keyword_hash}_two",
                "position": 2,
                "mock_content": f"""
                    <html><body>
                    <h1>{query} Instagram Directory</h1>
                    <div class="profiles">
                        <a href="https://instagram.com/pro_{keyword_hash}_delta">Pro Artist</a>
                        <a href="https://instagram.com/expert_{keyword_hash}_epsilon">Expert Creator</a>
                        <p>Follow @master_{keyword_hash}_zeta on Instagram</p>
                        <p>Check out instagram.com/guru_{keyword_hash}_eta</p>
                    </div>
                    </body></html>
                """
            },
            {
                "link": f"mock://social-directory-{keyword_hash}",
                "title": f"Social Media Directory - {query}",
                "snippet": f"Find {query} on Instagram: @social_{keyword_hash}_one @media_{keyword_hash}_two",
                "position": 3,
                "mock_content": f"""
                    <html><body>
                    <h1>Social Media Profiles for {query}</h1>
                    <section>
                        <h2>Instagram</h2>
                        <p>@social_{keyword_hash}_theta - Top rated {query}</p>
                        <p>@media_{keyword_hash}_iota - Popular {query}</p>
                        <p>https://instagram.com/viral_{keyword_hash}_kappa</p>
                        <p>Instagram: @trend_{keyword_hash}_lambda</p>
                    </section>
                    </body></html>
                """
            },
        ]
        
        return mock_results[:num_results]
    
    def search_for_instagram_profiles(
        self,
        keyword: str,
        queries: List[str],
        max_results_per_query: int = 10
    ) -> List[Dict]:
        """
        Execute multiple searches and collect Instagram-related results.
        
        Args:
            keyword: Original keyword for context
            queries: List of search queries to execute
            max_results_per_query: Max results per query
            
        Returns:
            Combined list of search results
        """
        all_results = []
        seen_urls = set()
        
        for query in queries:
            try:
                results = self.search(query, max_results_per_query)
                
                for result in results:
                    url = result.get("link", "")
                    if url and url not in seen_urls:
                        seen_urls.add(url)
                        result["source_query"] = query
                        all_results.append(result)
                        
            except SearchAPIError as e:
                logger.warning(f"Search failed for query '{query}': {e}")
                continue
        
        logger.info(f"Collected {len(all_results)} unique URLs from {len(queries)} queries")
        return all_results
    
    def get_usage_stats(self) -> Dict:
        """Get API usage statistics."""
        return {
            "request_count": self.request_count,
            "enabled": self.enabled,
            "has_api_key": bool(self.api_key)
        }
