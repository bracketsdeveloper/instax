"""
Configuration module for the Instagram Username Discovery Agent.
Handles environment variables and application settings.
"""

import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    database_url: str = Field(
        default="",
        alias="DATABASE_URL",
        description="PostgreSQL database connection URL"
    )
    
    serpapi_key: Optional[str] = Field(
        default=None,
        alias="SERPAPI_KEY",
        description="SerpAPI key for search engine queries"
    )
    
    openai_api_key: Optional[str] = Field(
        default=None,
        alias="OPENAI_API_KEY",
        description="OpenAI API key for agent orchestration"
    )
    
    batch_size: int = Field(
        default=10,
        description="Number of keywords to process in each batch"
    )
    
    max_results_per_search: int = Field(
        default=20,
        description="Maximum number of search results to fetch per query"
    )
    
    target_usernames_per_keyword: int = Field(
        default=50,
        description="Target number of usernames to collect per keyword"
    )
    
    min_usernames_per_keyword: int = Field(
        default=30,
        description="Minimum acceptable usernames per keyword"
    )
    
    request_delay_seconds: float = Field(
        default=1.0,
        description="Delay between API requests to respect rate limits"
    )
    
    max_retries: int = Field(
        default=3,
        description="Maximum number of retries for failed API calls"
    )
    
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR)"
    )
    
    output_csv_path: str = Field(
        default="results.csv",
        description="Path to output CSV file"
    )
    
    input_csv_path: str = Field(
        default="keywords.csv",
        description="Path to input keywords CSV file"
    )
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


def get_settings() -> Settings:
    """Get application settings singleton."""
    return Settings()


settings = get_settings()
