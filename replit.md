# Instagram Username Discovery Agent

## Overview
A production-ready automated system that discovers Instagram usernames for given keywords using legal and ToS-compliant methods. The system uses search engine APIs, public web pages, and optional third-party APIs to find 30-50 relevant Instagram profiles per keyword.

## Architecture
The system follows a modular architecture with clear separation of concerns:

```
src/
├── config.py           # Configuration management via pydantic-settings
├── models.py           # SQLAlchemy ORM models for PostgreSQL
├── storage.py          # Database and CSV storage operations
├── query_generator.py  # Search query generation logic
├── search_api.py       # SerpAPI integration
├── web_fetcher.py      # HTTP fetching and HTML parsing
├── extractor.py        # Username extraction and normalization
├── scorer.py           # Relevance scoring algorithms
├── tools.py            # Tool definitions for agent
└── agent.py            # Discovery agent orchestrator
```

## Key Components

### Discovery Agent (src/agent.py)
- Orchestrates the discovery process
- Supports both rule-based and LLM-based strategies
- Handles batch processing with callbacks

### Storage Layer (src/storage.py)
- PostgreSQL database with upsert support
- CSV export functionality
- Processing log tracking

### Web Fetcher (src/web_fetcher.py)
- Rate-limited HTTP client
- Instagram username pattern matching
- ToS-compliant extraction

### Relevance Scorer (src/scorer.py)
- Keyword matching in usernames
- Source ranking consideration
- Multiple source bonus

## Database Schema

### discovered_profiles table
- id: Primary key
- keyword: Search keyword
- instagram_username: Discovered username
- profile_url: Full Instagram URL
- source_type: search_engine | third_party_api | graph_api | other
- source_url_or_id: Source attribution
- relevance_score: 0.0 to 1.0
- created_at: Timestamp

### processing_logs table
- Tracks processing status per keyword
- Records success/failure and error messages

## Environment Variables
- DATABASE_URL: PostgreSQL connection string
- SERPAPI_KEY: SerpAPI key for search queries
- OPENAI_API_KEY: Optional, for LLM orchestration
- BATCH_SIZE: Keywords per batch (default: 10)
- TARGET_USERNAMES_PER_KEYWORD: Target count (default: 50)

## Running the Pipeline
```bash
python main.py --input keywords.csv --output results.csv
```

## Recent Changes
- Initial implementation of complete discovery pipeline
- Added modular architecture with separated concerns
- Implemented rate limiting and retry logic
- Created comprehensive logging system
