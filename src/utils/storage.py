"""
Storage and database management utilities for AI News WebCrawler.

This module provides functions for saving articles to JSON files and managing
a SQLite database for article storage and retrieval.
"""

import json
import sqlite3
import logging
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Union
from urllib.parse import urlparse, urlunparse

from .deduplicator import calculate_similarity, normalize_url

# Configure logging
logger = logging.getLogger(__name__)


def save_to_json(articles: List[Dict[str, Any]], output_dir: Union[str, Path], timestamp: Optional[str] = None) -> Path:
    """
    Save daily scraped articles to JSON file.
    
    Args:
        articles: List of article dictionaries to save
        output_dir: Directory path where JSON file will be saved
        timestamp: Optional timestamp string. If None, current timestamp is used.
                   Format should be YYYYMMDD_HHMM or will be generated.
    
    Returns:
        Path to the saved JSON file
    
    Raises:
        OSError: If directory creation or file writing fails
        ValueError: If articles is not a list
    """
    try:
        # Validate input
        if not isinstance(articles, list):
            raise ValueError("articles must be a list")
        
        # Convert output_dir to Path if it's a string
        output_path = Path(output_dir) if isinstance(output_dir, str) else output_dir
        
        # Create output directory if it doesn't exist
        output_path.mkdir(parents=True, exist_ok=True)
        
        # Generate timestamp if not provided
        if timestamp is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M")
        
        # Create filename
        filename = f"ai_news_{timestamp}.json"
        file_path = output_path / filename
        
        # Save articles to JSON
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(articles, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"Saved {len(articles)} articles to {file_path}")
        return file_path
    
    except OSError as e:
        logger.error(f"Failed to save JSON file: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error saving JSON file: {e}")
        raise


def init_database(db_path: Union[str, Path]) -> None:
    """
    Create SQLite database with articles table if it doesn't exist.
    
    Database schema:
        - id: INTEGER PRIMARY KEY AUTOINCREMENT
        - title: TEXT NOT NULL
        - url: TEXT UNIQUE NOT NULL
        - source: TEXT
        - date_published: TEXT
        - date_scraped: TEXT NOT NULL
        - summary: TEXT
        - engagement_json: TEXT (JSON string)
        - score: REAL
        - keywords_json: TEXT (JSON string)
    
    Args:
        db_path: Path to the SQLite database file
    
    Raises:
        sqlite3.Error: If database creation fails
    """
    try:
        # Convert db_path to Path if it's a string
        db_path_obj = Path(db_path) if isinstance(db_path, str) else db_path
        
        # Create parent directory if it doesn't exist
        db_path_obj.parent.mkdir(parents=True, exist_ok=True)
        
        # Connect to database (creates file if it doesn't exist)
        conn = sqlite3.connect(str(db_path_obj))
        cursor = conn.cursor()
        
        # Create articles table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                url TEXT UNIQUE NOT NULL,
                source TEXT,
                date_published TEXT,
                date_scraped TEXT NOT NULL,
                summary TEXT,
                engagement_json TEXT,
                score REAL,
                keywords_json TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create index on url for faster duplicate checking
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_url ON articles(url)
        """)
        
        # Create index on date_scraped for faster date queries
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_date_scraped ON articles(date_scraped)
        """)
        
        # Create index on score for faster priority queries
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_score ON articles(score)
        """)
        
        conn.commit()
        conn.close()
        
        logger.info(f"Database initialized at {db_path_obj}")
    
    except sqlite3.Error as e:
        logger.error(f"Database initialization failed: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error initializing database: {e}")
        raise


def check_duplicate(db_path: Union[str, Path], url: str, title: str, similarity_threshold: float = 0.9) -> bool:
    """
    Check if article exists by URL or 90% title similarity.
    
    Args:
        db_path: Path to the SQLite database file
        url: Article URL to check
        title: Article title to check
        similarity_threshold: Minimum similarity score to consider duplicate (default: 0.9)
    
    Returns:
        True if duplicate found, False otherwise
    
    Raises:
        sqlite3.Error: If database query fails
    """
    try:
        # Normalize URL for comparison
        normalized_url = normalize_url(url)
        
        # Connect to database
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # Check for exact URL match
        cursor.execute("SELECT url, title FROM articles WHERE url = ?", (normalized_url,))
        url_match = cursor.fetchone()
        
        if url_match:
            conn.close()
            logger.debug(f"Duplicate found by URL: {url}")
            return True
        
        # Check for similar titles
        cursor.execute("SELECT title FROM articles")
        existing_titles = [row[0] for row in cursor.fetchall()]
        
        conn.close()
        
        # Check title similarity
        for existing_title in existing_titles:
            similarity = calculate_similarity(title, existing_title)
            if similarity >= similarity_threshold:
                logger.debug(f"Duplicate found by title similarity ({similarity:.2f}): {title}")
                return True
        
        return False
    
    except sqlite3.Error as e:
        logger.error(f"Error checking duplicate: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error checking duplicate: {e}")
        raise


def insert_article(db_path: Union[str, Path], article_dict: Dict[str, Any]) -> bool:
    """
    Insert article into database.
    
    Args:
        db_path: Path to the SQLite database file
        article_dict: Dictionary containing article data with keys:
                     - title (required)
                     - url (required)
                     - source (optional)
                     - date_published (optional)
                     - date_scraped (optional, defaults to current timestamp)
                     - summary (optional)
                     - engagement_json (optional, dict or JSON string)
                     - score (optional)
                     - keywords_json (optional, dict or JSON string)
    
    Returns:
        True if article was inserted (new), False if it was a duplicate
    
    Raises:
        sqlite3.Error: If database operation fails
        ValueError: If required fields are missing
    """
    try:
        # Validate required fields
        if 'title' not in article_dict or 'url' not in article_dict:
            raise ValueError("article_dict must contain 'title' and 'url' fields")
        
        # Check for duplicate
        if check_duplicate(db_path, article_dict['url'], article_dict['title']):
            logger.debug(f"Article already exists, skipping: {article_dict.get('url')}")
            return False
        
        # Normalize URL
        normalized_url = normalize_url(article_dict['url'])
        
        # Prepare date_scraped
        date_scraped = article_dict.get('date_scraped')
        if date_scraped is None:
            date_scraped = datetime.now().isoformat()
        
        # Convert engagement_json to JSON string if it's a dict
        engagement_json = article_dict.get('engagement_json')
        if isinstance(engagement_json, dict):
            engagement_json = json.dumps(engagement_json)
        elif engagement_json is None:
            engagement_json = None
        
        # Convert keywords_json to JSON string if it's a dict
        keywords_json = article_dict.get('keywords_json')
        if isinstance(keywords_json, dict):
            keywords_json = json.dumps(keywords_json)
        elif keywords_json is None:
            keywords_json = None
        
        # Connect to database
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # Insert article
        cursor.execute("""
            INSERT INTO articles (
                title, url, source, date_published, date_scraped,
                summary, engagement_json, score, keywords_json
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            article_dict['title'],
            normalized_url,
            article_dict.get('source'),
            article_dict.get('date_published'),
            date_scraped,
            article_dict.get('summary'),
            engagement_json,
            article_dict.get('score'),
            keywords_json
        ))
        
        conn.commit()
        conn.close()
        
        logger.info(f"Inserted new article: {article_dict.get('title', 'Unknown')[:50]}")
        return True
    
    except sqlite3.IntegrityError as e:
        # URL might be duplicate despite check (race condition)
        logger.warning(f"Article insertion failed (likely duplicate): {e}")
        conn.close()
        return False
    except sqlite3.Error as e:
        logger.error(f"Database error inserting article: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error inserting article: {e}")
        raise


def get_articles_by_date(db_path: Union[str, Path], date: Union[str, datetime]) -> List[Dict[str, Any]]:
    """
    Retrieve all articles from specific date.
    
    Args:
        db_path: Path to the SQLite database file
        date: Date to filter by. Can be:
              - datetime object
              - ISO format string (YYYY-MM-DD)
              - Date string in YYYY-MM-DD format
    
    Returns:
        List of article dictionaries
    
    Raises:
        sqlite3.Error: If database query fails
        ValueError: If date format is invalid
    """
    try:
        # Parse date
        if isinstance(date, datetime):
            date_str = date.strftime("%Y-%m-%d")
        elif isinstance(date, str):
            # Try to parse ISO format or YYYY-MM-DD
            try:
                date_obj = datetime.fromisoformat(date.split('T')[0])
                date_str = date_obj.strftime("%Y-%m-%d")
            except ValueError:
                # Try direct YYYY-MM-DD format
                datetime.strptime(date, "%Y-%m-%d")
                date_str = date
        else:
            raise ValueError("date must be a datetime object or string in YYYY-MM-DD format")
        
        # Connect to database
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # Query articles by date (match date_scraped date part)
        cursor.execute("""
            SELECT id, title, url, source, date_published, date_scraped,
                   summary, engagement_json, score, keywords_json
            FROM articles
            WHERE DATE(date_scraped) = ?
            ORDER BY date_scraped DESC
        """, (date_str,))
        
        rows = cursor.fetchall()
        conn.close()
        
        # Convert rows to dictionaries
        articles = []
        for row in rows:
            article = {
                'id': row[0],
                'title': row[1],
                'url': row[2],
                'source': row[3],
                'date_published': row[4],
                'date_scraped': row[5],
                'summary': row[6],
                'engagement_json': json.loads(row[7]) if row[7] else None,
                'score': row[8],
                'keywords_json': json.loads(row[9]) if row[9] else None
            }
            articles.append(article)
        
        logger.info(f"Retrieved {len(articles)} articles for date {date_str}")
        return articles
    
    except sqlite3.Error as e:
        logger.error(f"Database error retrieving articles by date: {e}")
        raise
    except ValueError as e:
        logger.error(f"Invalid date format: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error retrieving articles by date: {e}")
        raise


def get_high_priority_articles(db_path: Union[str, Path], min_score: float = 7.5, days: int = 1) -> List[Dict[str, Any]]:
    """
    Get high-scoring recent articles.
    
    Args:
        db_path: Path to the SQLite database file
        min_score: Minimum score threshold (default: 7.5)
        days: Number of days to look back (default: 1)
    
    Returns:
        List of article dictionaries sorted by score (descending)
    
    Raises:
        sqlite3.Error: If database query fails
    """
    try:
        # Calculate cutoff date
        cutoff_date = datetime.now() - timedelta(days=days)
        cutoff_str = cutoff_date.isoformat()
        
        # Connect to database
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()
        
        # Query high-scoring articles
        cursor.execute("""
            SELECT id, title, url, source, date_published, date_scraped,
                   summary, engagement_json, score, keywords_json
            FROM articles
            WHERE score >= ? AND date_scraped >= ?
            ORDER BY score DESC, date_scraped DESC
        """, (min_score, cutoff_str))
        
        rows = cursor.fetchall()
        conn.close()
        
        # Convert rows to dictionaries
        articles = []
        for row in rows:
            article = {
                'id': row[0],
                'title': row[1],
                'url': row[2],
                'source': row[3],
                'date_published': row[4],
                'date_scraped': row[5],
                'summary': row[6],
                'engagement_json': json.loads(row[7]) if row[7] else None,
                'score': row[8],
                'keywords_json': json.loads(row[9]) if row[9] else None
            }
            articles.append(article)
        
        logger.info(f"Retrieved {len(articles)} high-priority articles (score >= {min_score}, last {days} days)")
        return articles
    
    except sqlite3.Error as e:
        logger.error(f"Database error retrieving high-priority articles: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error retrieving high-priority articles: {e}")
        raise

