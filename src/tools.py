"""
LangChain tools for the Instagram Username Discovery Agent.
Defines tools that the agent can use to discover Instagram profiles.
"""

import logging
from typing import List, Dict, Optional, Any

from .search_api import SearchAPIClient
from .query_generator import QueryGenerator
from .web_fetcher import WebFetcher
from .extractor import UsernameExtractor
from .scorer import RelevanceScorer

logger = logging.getLogger(__name__)


class SearchInstagramProfilesTool:
    """Tool for searching Instagram profiles using search engines."""
    
    name: str = "search_instagram_profiles"
    description: str = """
    Search for Instagram profiles related to a keyword using search engines.
    This tool generates search queries, fetches results, and extracts Instagram usernames
    from the discovered web pages. Returns a list of potential Instagram usernames.
    """
    
    def __init__(self):
        self.search_client = SearchAPIClient()
        self.query_generator = QueryGenerator()
        self.web_fetcher = WebFetcher()
        self.extractor = UsernameExtractor()
        self.scorer = RelevanceScorer()
    
    def run(self, keyword: str, num_queries: int = 5) -> List[Dict]:
        """Execute the Instagram profile search."""
        logger.info(f"Searching Instagram profiles for keyword: {keyword}")
        
        queries = self.query_generator.generate_queries(keyword, num_queries=num_queries)
        logger.debug(f"Generated {len(queries)} queries")
        
        search_results = self.search_client.search_for_instagram_profiles(
            keyword=keyword,
            queries=queries,
            max_results_per_query=10
        )
        logger.debug(f"Got {len(search_results)} search results")
        
        urls = [r.get("link") for r in search_results if r.get("link")]
        all_usernames = self.web_fetcher.process_urls(urls)
        
        deduplicated = self.extractor.deduplicate(all_usernames)
        
        scored = self.scorer.score_usernames(deduplicated, keyword)
        
        logger.info(f"Found {len(scored)} unique usernames for keyword: {keyword}")
        return scored


class ExtractUsernamesFromURLTool:
    """Tool for extracting Instagram usernames from a specific URL."""
    
    name: str = "extract_usernames_from_url"
    description: str = """
    Extract Instagram usernames from a specific URL.
    Fetches the page content and extracts any Instagram profile references.
    """
    
    def __init__(self):
        self.web_fetcher = WebFetcher()
        self.scorer = RelevanceScorer()
    
    def run(self, url: str, keyword: str) -> List[Dict]:
        """Extract usernames from URL."""
        usernames = self.web_fetcher.fetch_and_extract(url)
        scored = self.scorer.score_usernames(usernames, keyword)
        return scored


class GenerateSearchQueriesTool:
    """Tool for generating search queries for a keyword."""
    
    name: str = "generate_search_queries"
    description: str = """
    Generate multiple search queries for finding Instagram profiles related to a keyword.
    Returns a list of optimized search query strings.
    """
    
    def __init__(self):
        self.query_generator = QueryGenerator()
    
    def run(self, keyword: str, max_queries: int = 10) -> List[str]:
        """Generate search queries."""
        return self.query_generator.get_all_queries_for_keyword(keyword, max_queries)


def get_all_tools() -> List[Any]:
    """Get all available tools for the agent."""
    return [
        SearchInstagramProfilesTool(),
        ExtractUsernamesFromURLTool(),
        GenerateSearchQueriesTool(),
    ]
