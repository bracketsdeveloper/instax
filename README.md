# Instagram Username Discovery Agent

A production-ready automated system that discovers Instagram usernames for keywords using legal and ToS-compliant methods including search engine APIs and public web pages.

## Features

- **Keyword-based discovery**: Process thousands of keywords to find relevant Instagram profiles
- **Multiple search strategies**: Generates varied search queries for comprehensive coverage
- **Web page extraction**: Extracts Instagram usernames from search results
- **Relevance scoring**: Ranks discovered profiles by relevance to keywords
- **Deduplication**: Consolidates usernames from multiple sources
- **Batch processing**: Efficient processing with configurable batch sizes
- **Resume capability**: Automatically resumes from where it left off
- **Dual storage**: Saves results to both PostgreSQL database and CSV files
- **Rate limiting**: Respects API rate limits with configurable delays
- **Comprehensive logging**: Detailed logging for monitoring and debugging

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    Discovery Agent (Orchestrator)                │
├─────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │   Query     │  │   Search    │  │    Web      │              │
│  │ Generator   │  │  API Client │  │  Fetcher    │              │
│  └─────────────┘  └─────────────┘  └─────────────┘              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐              │
│  │  Username   │  │  Relevance  │  │   Storage   │              │
│  │  Extractor  │  │   Scorer    │  │   Manager   │              │
│  └─────────────┘  └─────────────┘  └─────────────┘              │
└─────────────────────────────────────────────────────────────────┘
```

## Setup Instructions

### 1. Environment Variables

Copy the example environment file and configure your settings:

```bash
cp .env.example .env
```

Edit `.env` and set the following:

- `DATABASE_URL`: PostgreSQL connection string (automatically provided on Replit)
- `SERPAPI_KEY`: Your SerpAPI key for search queries
- `OPENAI_API_KEY`: (Optional) OpenAI API key for LLM-based orchestration

### 2. Install Dependencies

Dependencies are automatically managed. The following packages are used:

- `langchain` & `langchain-openai`: Agent orchestration
- `sqlalchemy` & `psycopg2-binary`: Database operations
- `httpx`: HTTP client for web fetching
- `google-search-results`: SerpAPI SDK
- `pandas`: CSV operations
- `tenacity`: Retry logic
- `pydantic` & `pydantic-settings`: Configuration management

### 3. Prepare Keywords File

Create a `keywords.csv` file with a `keyword` column:

```csv
keyword
beatboxing artist
indie guitarist
street dancer
digital illustrator
```

Or use JSON format:

```json
{
  "keywords": [
    "beatboxing artist",
    "indie guitarist",
    "street dancer"
  ]
}
```

## Usage

### Basic Usage

```bash
python main.py --input keywords.csv
```

### Command Line Options

```bash
python main.py --help

Options:
  --input, -i       Input keywords file (CSV or JSON). Default: keywords.csv
  --output, -o      Output CSV file. Default: results.csv
  --batch-size, -b  Keywords per batch. Default: 10
  --use-llm         Use LLM-based agent for intelligent orchestration
  --no-resume       Reprocess all keywords (ignore previous progress)
  --verbose, -v     Enable verbose logging
```

### Examples

```bash
# Process keywords with custom output file
python main.py --input keywords.csv --output my_results.csv

# Process in larger batches
python main.py --input keywords.csv --batch-size 20

# Use LLM for intelligent orchestration (requires OPENAI_API_KEY)
python main.py --input keywords.csv --use-llm

# Reprocess all keywords from scratch
python main.py --input keywords.csv --no-resume

# Enable verbose logging
python main.py --input keywords.csv --verbose
```

## Output Format

### CSV Output (results.csv)

| Column | Description |
|--------|-------------|
| keyword | The search keyword |
| instagram_username | Discovered Instagram username |
| profile_url | Full Instagram profile URL |
| source_type | Source of discovery (search_engine, third_party_api, graph_api, other) |
| source_url_or_id | URL or ID of the source where username was found |
| relevance_score | Relevance score (0-1) based on keyword matching |
| created_at | Timestamp of discovery |

### Database Schema

The same schema is used for the PostgreSQL `discovered_profiles` table:

```sql
CREATE TABLE discovered_profiles (
    id SERIAL PRIMARY KEY,
    keyword VARCHAR(500) NOT NULL,
    instagram_username VARCHAR(255) NOT NULL,
    profile_url VARCHAR(500) NOT NULL,
    source_type VARCHAR(50) NOT NULL,
    source_url_or_id TEXT,
    relevance_score FLOAT DEFAULT 0.0,
    created_at TIMESTAMP DEFAULT NOW(),
    UNIQUE(keyword, instagram_username)
);
```

## Module Structure

```
src/
├── __init__.py          # Package initialization
├── config.py            # Configuration and settings
├── models.py            # SQLAlchemy database models
├── storage.py           # Storage layer (DB + CSV)
├── query_generator.py   # Search query generation
├── search_api.py        # SerpAPI integration
├── web_fetcher.py       # Web page fetching and parsing
├── extractor.py         # Username extraction and deduplication
├── scorer.py            # Relevance scoring
├── tools.py             # LangChain tools
└── agent.py             # Discovery agent orchestrator
```

## Data Collection Process

For each keyword, the system:

1. **Generates search queries**: Creates multiple variations like "keyword instagram", "keyword instagram profile", etc.

2. **Searches web pages**: Uses SerpAPI to find pages mentioning Instagram profiles

3. **Extracts usernames**: Parses each result page to find Instagram profile URLs and @mentions

4. **Deduplicates**: Consolidates usernames found across multiple sources

5. **Scores relevance**: Ranks profiles based on keyword matching in username, mention frequency, and source ranking

6. **Stores results**: Saves top 30-50 usernames to database and CSV

## Compliance Notes

This system uses only ToS-compliant methods:

- Search engine APIs (SerpAPI) for web searches
- Public web pages that list Instagram profiles
- No direct Instagram scraping
- No bypassing of anti-bot protections

## Logging

Logs are written to both console and `discovery.log` file:

- Per-keyword progress and results
- API request counts
- Errors and rate limiting events

## Scaling Considerations

- **Batch processing**: Process keywords in configurable batches
- **Resume capability**: Automatically skip already-processed keywords
- **Rate limiting**: Configurable delays between API requests
- **Retry logic**: Automatic retries with exponential backoff
