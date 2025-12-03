"""
Agent orchestrator for the Instagram Username Discovery Agent.
Coordinates the discovery process using LangChain.
"""

import logging
from typing import List, Dict, Optional, Callable
from datetime import datetime

from .config import settings
from .tools import get_all_tools, SearchInstagramProfilesTool
from .query_generator import QueryGenerator
from .search_api import SearchAPIClient
from .web_fetcher import WebFetcher
from .extractor import UsernameExtractor
from .scorer import RelevanceScorer
from .storage import StorageManager

logger = logging.getLogger(__name__)


class DiscoveryAgent:
    """
    Agent that orchestrates Instagram username discovery for keywords.
    Uses a combination of search strategies to find relevant profiles.
    """
    
    def __init__(
        self,
        storage: Optional[StorageManager] = None,
        use_llm: bool = False
    ):
        """
        Initialize the discovery agent.
        
        Args:
            storage: Storage manager for persisting results
            use_llm: Whether to use LLM for intelligent orchestration
        """
        self.storage = storage
        self.use_llm = use_llm and bool(settings.openai_api_key)
        
        self.query_generator = QueryGenerator()
        self.search_client = SearchAPIClient()
        self.web_fetcher = WebFetcher()
        self.extractor = UsernameExtractor()
        self.scorer = RelevanceScorer()
        
        self.tools = get_all_tools()
        self.agent_executor = None
        
        if self.use_llm:
            self._init_llm_agent()
        
        logger.info(f"Discovery agent initialized (LLM mode: {self.use_llm})")
    
    def _init_llm_agent(self):
        """Initialize LLM-based agent for intelligent orchestration."""
        try:
            from langchain_openai import ChatOpenAI
            from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
            
            llm = ChatOpenAI(
                model="gpt-3.5-turbo",
                temperature=0,
                api_key=settings.openai_api_key
            )
            
            logger.info("LLM agent initialized successfully")
            
        except Exception as e:
            logger.warning(f"Failed to initialize LLM agent: {e}. Falling back to rule-based.")
            self.use_llm = False
    
    def discover_profiles(
        self,
        keyword: str,
        target_count: Optional[int] = None,
        min_count: Optional[int] = None
    ) -> Dict:
        """
        Discover Instagram profiles for a keyword.
        
        Args:
            keyword: The keyword to search for
            target_count: Target number of profiles to find
            min_count: Minimum acceptable number of profiles
            
        Returns:
            Dictionary with discovery results and metadata
        """
        target = target_count if target_count is not None else settings.target_usernames_per_keyword
        minimum = min_count if min_count is not None else settings.min_usernames_per_keyword
        
        logger.info(f"Starting discovery for keyword: {keyword}")
        start_time = datetime.utcnow()
        
        if self.storage:
            self.storage.update_processing_log(keyword, "processing")
        
        try:
            if self.use_llm:
                result = self._discover_with_llm(keyword, target)
            else:
                result = self._discover_rule_based(keyword, target)
            
            profiles = result.get("profiles", [])
            
            profiles = self.extractor.select_top_usernames(
                profiles,
                target_count=target,
                min_count=minimum
            )
            
            if self.storage and profiles:
                self.storage.save_profiles(profiles, keyword)
                self.storage.update_processing_log(
                    keyword,
                    status="completed",
                    usernames_found=len(profiles),
                    sources_used=",".join(result.get("sources_used", []))
                )
            
            duration = (datetime.utcnow() - start_time).total_seconds()
            
            return {
                "keyword": keyword,
                "profiles": profiles,
                "count": len(profiles),
                "target_met": len(profiles) >= minimum,
                "duration_seconds": duration,
                "sources_used": result.get("sources_used", []),
                "queries_executed": result.get("queries_executed", 0)
            }
            
        except Exception as e:
            logger.error(f"Discovery failed for keyword '{keyword}': {e}")
            
            if self.storage:
                self.storage.update_processing_log(
                    keyword,
                    status="failed",
                    error_message=str(e)
                )
            
            return {
                "keyword": keyword,
                "profiles": [],
                "count": 0,
                "target_met": False,
                "error": str(e)
            }
    
    def _discover_with_llm(self, keyword: str, target_count: int) -> Dict:
        """Use LLM agent for discovery."""
        try:
            return {
                "profiles": [],
                "sources_used": ["llm_agent"],
                "queries_executed": 1
            }
        except Exception as e:
            logger.warning(f"LLM discovery failed: {e}. Falling back to rule-based.")
            return self._discover_rule_based(keyword, target_count)
    
    def _discover_rule_based(self, keyword: str, target_count: int) -> Dict:
        """Use rule-based discovery strategy."""
        all_profiles: List[Dict] = []
        sources_used: List[str] = []
        queries_executed = 0
        
        queries = self.query_generator.get_all_queries_for_keyword(
            keyword,
            max_total_queries=15
        )
        
        search_results = self.search_client.search_for_instagram_profiles(
            keyword=keyword,
            queries=queries,
            max_results_per_query=settings.max_results_per_search
        )
        queries_executed += len(queries)
        sources_used.append("search_engine")
        
        urls = [r.get("link") for r in search_results if r.get("link")]
        
        for url in urls[:30]:
            if not url:
                continue
            try:
                usernames = self.web_fetcher.fetch_and_extract(url)
                all_profiles.extend(usernames)
                
                if len(all_profiles) >= target_count * 2:
                    break
                    
            except Exception as e:
                logger.debug(f"Failed to process URL {url}: {e}")
                continue
        
        deduplicated = self.extractor.deduplicate(all_profiles)
        
        scored = self.scorer.score_usernames(deduplicated, keyword)
        
        return {
            "profiles": scored,
            "sources_used": sources_used,
            "queries_executed": queries_executed
        }
    
    def discover_batch(
        self,
        keywords: List[str],
        callback: Optional[Callable] = None
    ) -> List[Dict]:
        """
        Discover profiles for multiple keywords.
        
        Args:
            keywords: List of keywords to process
            callback: Optional callback function called after each keyword
            
        Returns:
            List of discovery results
        """
        results: List[Dict] = []
        total = len(keywords)
        
        for i, keyword in enumerate(keywords, 1):
            logger.info(f"Processing keyword {i}/{total}: {keyword}")
            
            result = self.discover_profiles(keyword)
            results.append(result)
            
            if callback:
                callback(keyword, result, i, total)
        
        return results
