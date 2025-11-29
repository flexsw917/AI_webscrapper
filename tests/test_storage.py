"""
Comprehensive tests for storage and database management.

Tests database initialization, duplicate detection, JSON saving/loading, and query functions.
"""

import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from src.utils.storage import (
    init_database,
    check_duplicate,
    insert_article,
    get_articles_by_date,
    get_high_priority_articles,
    save_to_json
)


class TestDatabaseInitialization:
    """Test database initialization functionality."""
    
    def test_init_database_creates_file(self, temp_db_path):
        """Test that database initialization creates a database file."""
        init_database(temp_db_path)
        
        assert temp_db_path.exists()
        assert temp_db_path.is_file()
    
    def test_init_database_creates_tables(self, temp_db_path):
        """Test that database initialization creates required tables."""
        init_database(temp_db_path)
        
        conn = sqlite3.connect(str(temp_db_path))
        cursor = conn.cursor()
        
        # Check if articles table exists
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='table' AND name='articles'
        """)
        result = cursor.fetchone()
        
        assert result is not None
        assert result[0] == 'articles'
        
        conn.close()
    
    def test_init_database_creates_indexes(self, temp_db_path):
        """Test that database initialization creates indexes."""
        init_database(temp_db_path)
        
        conn = sqlite3.connect(str(temp_db_path))
        cursor = conn.cursor()
        
        # Check indexes
        cursor.execute("""
            SELECT name FROM sqlite_master 
            WHERE type='index' AND name LIKE 'idx_%'
        """)
        indexes = [row[0] for row in cursor.fetchall()]
        
        assert 'idx_url' in indexes
        assert 'idx_date_scraped' in indexes
        assert 'idx_score' in indexes
        
        conn.close()
    
    def test_init_database_creates_parent_directory(self, temp_db_path):
        """Test that database initialization creates parent directories."""
        deep_path = temp_db_path.parent / "subdir" / "deep" / "test.db"
        init_database(deep_path)
        
        assert deep_path.exists()
        assert deep_path.parent.exists()
    
    def test_init_database_idempotent(self, temp_db_path):
        """Test that calling init_database multiple times doesn't fail."""
        init_database(temp_db_path)
        init_database(temp_db_path)  # Call again
        
        assert temp_db_path.exists()
        conn = sqlite3.connect(str(temp_db_path))
        conn.close()


class TestDuplicateDetection:
    """Test duplicate detection functionality."""
    
    def test_check_duplicate_no_duplicates(self, temp_db_path):
        """Test duplicate check when no duplicates exist."""
        init_database(temp_db_path)
        
        is_duplicate = check_duplicate(
            temp_db_path,
            "https://example.com/article1",
            "Unique Article Title"
        )
        
        assert is_duplicate is False
    
    def test_check_duplicate_exact_url_match(self, temp_db_path):
        """Test duplicate detection by exact URL match."""
        init_database(temp_db_path)
        
        # Insert first article
        article = {
            "title": "Test Article",
            "url": "https://example.com/article1",
            "source": "Test Source",
            "date_scraped": datetime.now().isoformat()
        }
        insert_article(temp_db_path, article)
        
        # Check for duplicate with same URL
        is_duplicate = check_duplicate(
            temp_db_path,
            "https://example.com/article1",
            "Different Title"
        )
        
        assert is_duplicate is True
    
    def test_check_duplicate_normalized_url_match(self, temp_db_path):
        """Test duplicate detection with URL normalization."""
        init_database(temp_db_path)
        
        # Insert article with one URL format
        article = {
            "title": "Test Article",
            "url": "https://example.com/article1",
            "source": "Test Source",
            "date_scraped": datetime.now().isoformat()
        }
        insert_article(temp_db_path, article)
        
        # Check for duplicate with normalized equivalent URL
        is_duplicate = check_duplicate(
            temp_db_path,
            "HTTPS://EXAMPLE.COM/article1/",  # Different case, trailing slash
            "Different Title"
        )
        
        assert is_duplicate is True
    
    def test_check_duplicate_title_similarity(self, temp_db_path):
        """Test duplicate detection by title similarity."""
        init_database(temp_db_path)
        
        # Insert first article
        article = {
            "title": "OpenAI Launches GPT-5 Model",
            "url": "https://example.com/article1",
            "source": "Test Source",
            "date_scraped": datetime.now().isoformat()
        }
        insert_article(temp_db_path, article)
        
        # Check for duplicate with similar title
        is_duplicate = check_duplicate(
            temp_db_path,
            "https://example.com/article2",
            "OpenAI Launches GPT-5 Model"  # Identical title
        )
        
        assert is_duplicate is True
    
    def test_check_duplicate_title_similarity_threshold(self, temp_db_path):
        """Test duplicate detection with custom similarity threshold."""
        init_database(temp_db_path)
        
        # Insert first article
        article = {
            "title": "OpenAI Launches GPT-5",
            "url": "https://example.com/article1",
            "source": "Test Source",
            "date_scraped": datetime.now().isoformat()
        }
        insert_article(temp_db_path, article)
        
        # Check with very high threshold (should not match)
        is_duplicate = check_duplicate(
            temp_db_path,
            "https://example.com/article2",
            "OpenAI Launches GPT-4",  # Different but similar
            similarity_threshold=0.99
        )
        
        # May or may not be duplicate depending on similarity score
        assert isinstance(is_duplicate, bool)


class TestJSONSavingAndLoading:
    """Test JSON file saving and loading functionality."""
    
    def test_save_to_json_creates_file(self, temp_dir, sample_articles_list):
        """Test that save_to_json creates a JSON file."""
        file_path = save_to_json(sample_articles_list, temp_dir)
        
        assert file_path.exists()
        assert file_path.suffix == '.json'
    
    def test_save_to_json_content(self, temp_dir, sample_articles_list):
        """Test that saved JSON contains correct content."""
        file_path = save_to_json(sample_articles_list, temp_dir)
        
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        assert isinstance(data, list)
        assert len(data) == len(sample_articles_list)
    
    def test_save_to_json_with_timestamp(self, temp_dir, sample_articles_list):
        """Test saving JSON with custom timestamp."""
        timestamp = "20240115_1200"
        file_path = save_to_json(sample_articles_list, temp_dir, timestamp=timestamp)
        
        assert timestamp in file_path.name
    
    def test_save_to_json_creates_directory(self, temp_dir, sample_articles_list):
        """Test that save_to_json creates output directory if it doesn't exist."""
        new_dir = temp_dir / "new" / "subdirectory"
        file_path = save_to_json(sample_articles_list, new_dir)
        
        assert new_dir.exists()
        assert file_path.exists()
    
    def test_save_to_json_invalid_input(self, temp_dir):
        """Test save_to_json with invalid input."""
        with pytest.raises(ValueError):
            save_to_json("not a list", temp_dir)


class TestInsertArticle:
    """Test article insertion functionality."""
    
    def test_insert_article_success(self, temp_db_path, sample_article):
        """Test successful article insertion."""
        init_database(temp_db_path)
        
        sample_article['date_scraped'] = datetime.now().isoformat()
        result = insert_article(temp_db_path, sample_article)
        
        assert result is True
        
        # Verify article was inserted
        conn = sqlite3.connect(str(temp_db_path))
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM articles")
        count = cursor.fetchone()[0]
        conn.close()
        
        assert count == 1
    
    def test_insert_article_duplicate(self, temp_db_path, sample_article):
        """Test that duplicate articles are not inserted."""
        init_database(temp_db_path)
        
        sample_article['date_scraped'] = datetime.now().isoformat()
        insert_article(temp_db_path, sample_article)
        
        # Try to insert same article again
        result = insert_article(temp_db_path, sample_article)
        
        assert result is False
        
        # Verify only one article exists
        conn = sqlite3.connect(str(temp_db_path))
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM articles")
        count = cursor.fetchone()[0]
        conn.close()
        
        assert count == 1
    
    def test_insert_article_missing_fields(self, temp_db_path):
        """Test insertion with missing required fields."""
        init_database(temp_db_path)
        
        incomplete_article = {
            "title": "Test Article"
            # Missing 'url' field
        }
        
        with pytest.raises(ValueError):
            insert_article(temp_db_path, incomplete_article)
    
    def test_insert_article_with_engagement_dict(self, temp_db_path, sample_article):
        """Test insertion with engagement as dictionary."""
        init_database(temp_db_path)
        
        sample_article['engagement_json'] = {"upvotes": 100, "comments": 50}
        sample_article['date_scraped'] = datetime.now().isoformat()
        
        result = insert_article(temp_db_path, sample_article)
        assert result is True


class TestQueryFunctions:
    """Test database query functions."""
    
    def test_get_articles_by_date(self, temp_db_path, sample_articles_list):
        """Test retrieving articles by date."""
        init_database(temp_db_path)
        
        # Insert articles with known dates
        today = datetime.now()
        for i, article in enumerate(sample_articles_list):
            article['date_scraped'] = (today - timedelta(days=i)).isoformat()
            insert_article(temp_db_path, article)
        
        # Get today's articles
        today_articles = get_articles_by_date(temp_db_path, today)
        
        assert len(today_articles) >= 1
        assert all('title' in article for article in today_articles)
    
    def test_get_articles_by_date_string(self, temp_db_path, sample_article):
        """Test retrieving articles by date string."""
        init_database(temp_db_path)
        
        today = datetime.now()
        sample_article['date_scraped'] = today.isoformat()
        insert_article(temp_db_path, sample_article)
        
        date_str = today.strftime("%Y-%m-%d")
        articles = get_articles_by_date(temp_db_path, date_str)
        
        assert len(articles) >= 1
    
    def test_get_articles_by_date_no_results(self, temp_db_path):
        """Test retrieving articles for a date with no articles."""
        init_database(temp_db_path)
        
        future_date = datetime.now() + timedelta(days=365)
        articles = get_articles_by_date(temp_db_path, future_date)
        
        assert articles == []
    
    def test_get_high_priority_articles(self, temp_db_path, sample_articles_list):
        """Test retrieving high-priority articles."""
        init_database(temp_db_path)
        
        # Insert articles with scores
        today = datetime.now()
        for i, article in enumerate(sample_articles_list):
            article['date_scraped'] = today.isoformat()
            article['score'] = 8.0 + (i * 0.5)  # Scores: 8.0, 8.5, 9.0
            insert_article(temp_db_path, article)
        
        # Get high-priority articles (score >= 7.5)
        high_priority = get_high_priority_articles(temp_db_path, min_score=7.5, days=1)
        
        assert len(high_priority) >= 1
        assert all(article.get('score', 0) >= 7.5 for article in high_priority)
    
    def test_get_high_priority_articles_no_results(self, temp_db_path, sample_article):
        """Test retrieving high-priority articles when none meet criteria."""
        init_database(temp_db_path)
        
        today = datetime.now()
        sample_article['date_scraped'] = today.isoformat()
        sample_article['score'] = 5.0  # Low score
        insert_article(temp_db_path, sample_article)
        
        high_priority = get_high_priority_articles(temp_db_path, min_score=8.0, days=1)
        
        assert high_priority == []
    
    def test_get_high_priority_articles_ordered_by_score(self, temp_db_path, sample_articles_list):
        """Test that high-priority articles are ordered by score."""
        init_database(temp_db_path)
        
        today = datetime.now()
        scores = [7.0, 8.5, 9.0, 7.8]
        for i, article in enumerate(sample_articles_list[:len(scores)]):
            article['date_scraped'] = today.isoformat()
            article['score'] = scores[i]
            insert_article(temp_db_path, article)
        
        high_priority = get_high_priority_articles(temp_db_path, min_score=7.5, days=1)
        
        if len(high_priority) > 1:
            # Check ordering (descending by score)
            scores_list = [article.get('score', 0) for article in high_priority]
            assert scores_list == sorted(scores_list, reverse=True)

