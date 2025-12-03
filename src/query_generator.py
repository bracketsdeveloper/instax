"""
Search query generator for the Instagram Username Discovery Agent.
Generates varied search queries to maximize Instagram profile discovery.
"""

import logging
from typing import List, Dict

logger = logging.getLogger(__name__)


class QueryGenerator:
    """Generates search queries for finding Instagram profiles related to keywords."""
    
    QUERY_TEMPLATES = [
        '"{keyword}" instagram',
        '"{keyword}" instagram profile',
        '"{keyword}" instagram artist',
        '"{keyword}" instagram creator',
        '"{keyword}" instagram account',
        '{keyword} instagram.com',
        'site:instagram.com "{keyword}"',
        '"{keyword}" @instagram',
        '"{keyword}" creators instagram',
        '"{keyword}" performers instagram',
        '"{keyword}" influencer instagram',
        '{keyword} "follow on instagram"',
        '"{keyword}" bio instagram',
    ]
    
    DOMAIN_SPECIFIC_TEMPLATES = {
        "artist": [
            '"{keyword}" artist portfolio instagram',
            '"{keyword}" art instagram',
        ],
        "musician": [
            '"{keyword}" musician instagram',
            '"{keyword}" music instagram',
            '"{keyword}" band instagram',
        ],
        "performer": [
            '"{keyword}" performer instagram',
            '"{keyword}" performer profile',
        ],
        "creator": [
            '"{keyword}" content creator instagram',
            '"{keyword}" digital creator',
        ],
    }
    
    def __init__(self):
        """Initialize the query generator."""
        self.generated_queries: Dict[str, List[str]] = {}
    
    def generate_queries(
        self,
        keyword: str,
        num_queries: int = 10,
        include_domain_specific: bool = True
    ) -> List[str]:
        """
        Generate search queries for a keyword.
        
        Args:
            keyword: The keyword to generate queries for
            num_queries: Maximum number of queries to generate
            include_domain_specific: Whether to include domain-specific templates
            
        Returns:
            List of search query strings
        """
        queries = []
        
        for template in self.QUERY_TEMPLATES[:num_queries]:
            query = template.format(keyword=keyword)
            queries.append(query)
        
        if include_domain_specific:
            keyword_lower = keyword.lower()
            for domain, templates in self.DOMAIN_SPECIFIC_TEMPLATES.items():
                if domain in keyword_lower or self._is_related_domain(keyword_lower, domain):
                    for template in templates:
                        if len(queries) < num_queries + 5:
                            query = template.format(keyword=keyword)
                            if query not in queries:
                                queries.append(query)
        
        self.generated_queries[keyword] = queries
        logger.debug(f"Generated {len(queries)} queries for keyword: {keyword}")
        
        return queries
    
    def _is_related_domain(self, keyword: str, domain: str) -> bool:
        """Check if keyword is related to a domain."""
        domain_keywords = {
            "artist": ["painter", "illustrator", "sculptor", "designer", "visual"],
            "musician": ["singer", "guitarist", "drummer", "dj", "beatbox", "rapper", "vocalist"],
            "performer": ["dancer", "actor", "comedian", "magician", "circus"],
            "creator": ["youtuber", "tiktoker", "influencer", "blogger", "vlogger"],
        }
        
        related_terms = domain_keywords.get(domain, [])
        return any(term in keyword for term in related_terms)
    
    def generate_variations(self, keyword: str) -> List[str]:
        """
        Generate keyword variations for broader search coverage.
        
        Args:
            keyword: Original keyword
            
        Returns:
            List of keyword variations
        """
        variations = [keyword]
        
        words = keyword.split()
        if len(words) > 1:
            variations.append(" ".join(reversed(words)))
            
            for i, word in enumerate(words):
                if word.lower() not in ["the", "a", "an", "and", "or"]:
                    partial = " ".join(words[:i] + words[i+1:])
                    if partial and partial not in variations:
                        variations.append(partial)
        
        if "artist" in keyword.lower() and "artists" not in keyword.lower():
            variations.append(keyword.replace("artist", "artists"))
        elif "artists" in keyword.lower():
            variations.append(keyword.replace("artists", "artist"))
        
        return variations[:5]
    
    def get_all_queries_for_keyword(
        self,
        keyword: str,
        max_total_queries: int = 20
    ) -> List[str]:
        """
        Get all possible queries for a keyword including variations.
        
        Args:
            keyword: The keyword to search for
            max_total_queries: Maximum total queries to return
            
        Returns:
            List of unique search queries
        """
        all_queries = []
        seen = set()
        
        main_queries = self.generate_queries(keyword, num_queries=10)
        for q in main_queries:
            if q not in seen:
                all_queries.append(q)
                seen.add(q)
        
        variations = self.generate_variations(keyword)
        for variation in variations[1:]:
            if len(all_queries) >= max_total_queries:
                break
            var_queries = self.generate_queries(variation, num_queries=3)
            for q in var_queries:
                if q not in seen and len(all_queries) < max_total_queries:
                    all_queries.append(q)
                    seen.add(q)
        
        logger.info(f"Generated {len(all_queries)} total queries for keyword: {keyword}")
        return all_queries
