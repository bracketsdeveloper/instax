"""
Main CLI runner for the Instagram Username Discovery Agent.
Handles batch processing of keywords and orchestrates the discovery pipeline.
"""

import os
import sys
import csv
import json
import logging
import argparse
from datetime import datetime
from typing import List, Optional
from pathlib import Path

from src.config import settings
from src.storage import StorageManager
from src.agent import DiscoveryAgent

logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('discovery.log')
    ]
)
logger = logging.getLogger(__name__)


def load_keywords(file_path: str) -> List[str]:
    """
    Load keywords from a CSV or JSON file.
    
    Args:
        file_path: Path to the keywords file
        
    Returns:
        List of keywords
    """
    path = Path(file_path)
    
    if not path.exists():
        raise FileNotFoundError(f"Keywords file not found: {file_path}")
    
    keywords = []
    
    if path.suffix.lower() == '.json':
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            if isinstance(data, list):
                keywords = [str(k).strip() for k in data if k]
            elif isinstance(data, dict) and 'keywords' in data:
                keywords = [str(k).strip() for k in data['keywords'] if k]
    else:
        with open(path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                keyword = row.get('keyword', '').strip()
                if keyword:
                    keywords.append(keyword)
    
    unique_keywords = list(dict.fromkeys(keywords))
    logger.info(f"Loaded {len(unique_keywords)} unique keywords from {file_path}")
    
    return unique_keywords


def progress_callback(keyword: str, result: dict, current: int, total: int):
    """Callback to display progress during batch processing."""
    status = "SUCCESS" if result.get("target_met") else "PARTIAL"
    count = result.get("count", 0)
    
    print(f"[{current}/{total}] {status}: '{keyword}' - Found {count} usernames")


def run_discovery(
    input_file: str,
    output_file: Optional[str] = None,
    batch_size: Optional[int] = None,
    use_llm: bool = False,
    resume: bool = True
):
    """
    Run the Instagram username discovery pipeline.
    
    Args:
        input_file: Path to keywords CSV/JSON file
        output_file: Path to output CSV file
        batch_size: Number of keywords per batch
        use_llm: Whether to use LLM-based agent
        resume: Whether to skip already processed keywords
    """
    output_file = output_file or settings.output_csv_path
    batch_size = batch_size or settings.batch_size
    
    logger.info("=" * 60)
    logger.info("Instagram Username Discovery Agent")
    logger.info("=" * 60)
    
    keywords = load_keywords(input_file)
    
    if not keywords:
        logger.error("No keywords to process")
        return
    
    storage = StorageManager()
    
    if resume:
        pending_keywords = storage.get_pending_keywords(keywords)
        skipped = len(keywords) - len(pending_keywords)
        if skipped > 0:
            logger.info(f"Resuming: skipping {skipped} already processed keywords")
        keywords = pending_keywords
    
    if not keywords:
        logger.info("All keywords already processed. Use --no-resume to reprocess.")
        storage.export_to_csv(output_file)
        return
    
    agent = DiscoveryAgent(storage=storage, use_llm=use_llm)
    
    total_keywords = len(keywords)
    total_profiles = 0
    successful = 0
    failed = 0
    
    start_time = datetime.utcnow()
    
    for batch_start in range(0, total_keywords, batch_size):
        batch_end = min(batch_start + batch_size, total_keywords)
        batch = keywords[batch_start:batch_end]
        
        logger.info(f"\nProcessing batch {batch_start//batch_size + 1}: "
                   f"keywords {batch_start + 1}-{batch_end} of {total_keywords}")
        
        results = agent.discover_batch(batch, callback=progress_callback)
        
        for result in results:
            if result.get("target_met"):
                successful += 1
            elif result.get("count", 0) > 0:
                successful += 1
            else:
                failed += 1
            total_profiles += result.get("count", 0)
        
        storage.export_to_csv(output_file)
        
        stats = storage.get_stats()
        logger.info(f"Batch complete. Total profiles in DB: {stats['total_profiles']}")
    
    duration = (datetime.utcnow() - start_time).total_seconds()
    
    print("\n" + "=" * 60)
    print("DISCOVERY COMPLETE")
    print("=" * 60)
    print(f"Keywords processed: {total_keywords}")
    print(f"Successful: {successful}")
    print(f"Failed: {failed}")
    print(f"Total profiles found: {total_profiles}")
    print(f"Duration: {duration:.1f} seconds")
    print(f"Results exported to: {output_file}")
    print("=" * 60)
    
    logger.info(f"Discovery complete. {total_profiles} profiles found in {duration:.1f}s")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description="Instagram Username Discovery Agent",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --input keywords.csv
  python main.py --input keywords.csv --output results.csv --batch-size 20
  python main.py --input keywords.json --use-llm
        """
    )
    
    parser.add_argument(
        '--input', '-i',
        default=settings.input_csv_path,
        help=f'Input keywords file (CSV or JSON). Default: {settings.input_csv_path}'
    )
    
    parser.add_argument(
        '--output', '-o',
        default=settings.output_csv_path,
        help=f'Output CSV file. Default: {settings.output_csv_path}'
    )
    
    parser.add_argument(
        '--batch-size', '-b',
        type=int,
        default=settings.batch_size,
        help=f'Keywords per batch. Default: {settings.batch_size}'
    )
    
    parser.add_argument(
        '--use-llm',
        action='store_true',
        help='Use LLM-based agent for intelligent orchestration'
    )
    
    parser.add_argument(
        '--no-resume',
        action='store_true',
        help='Reprocess all keywords (ignore previous progress)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        run_discovery(
            input_file=args.input,
            output_file=args.output,
            batch_size=args.batch_size,
            use_llm=args.use_llm,
            resume=not args.no_resume
        )
    except FileNotFoundError as e:
        logger.error(str(e))
        print(f"\nError: {e}")
        print("Create a keywords.csv file with a 'keyword' column.")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\nDiscovery interrupted by user.")
        logger.info("Discovery interrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.exception(f"Discovery failed: {e}")
        print(f"\nError: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
