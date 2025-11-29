"""
Pytest configuration and fixtures for AI News WebCrawler tests.
"""

import json
import os
import sqlite3
import tempfile
from pathlib import Path
from unittest.mock import Mock, MagicMock, patch
from typing import Dict, List, Any

import pytest
from bs4 import BeautifulSoup

# Set up test fixtures directory
FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture
def fixtures_dir():
    """Return the path to the fixtures directory."""
    return FIXTURES_DIR


@pytest.fixture
def temp_dir():
    """Create a temporary directory for test outputs."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def temp_db_path(temp_dir):
    """Create a temporary database file path."""
    return temp_dir / "test_articles.db"


@pytest.fixture
def sample_article():
    """Create a sample article dictionary for testing."""
    return {
        "title": "OpenAI Launches New GPT Model with Breakthrough Features",
        "url": "https://openai.com/blog/new-gpt-model",
        "source": "TechCrunch",
        "date_published": "2024-01-15T10:00:00",
        "summary": "OpenAI announces a new GPT model with significant improvements.",
        "engagement": {
            "upvotes": 5000,
            "comments": 200
        }
    }


@pytest.fixture
def sample_articles_list(sample_article):
    """Create a list of sample articles."""
    return [
        sample_article,
        {
            "title": "Anthropic Releases Claude 3 with Enhanced Capabilities",
            "url": "https://anthropic.com/news/claude-3",
            "source": "The Verge",
            "date_published": "2024-01-14T15:30:00",
            "summary": "Anthropic unveils Claude 3 with improved reasoning.",
            "engagement": {
                "upvotes": 3000,
                "comments": 150
            }
        },
        {
            "title": "Google DeepMind Achieves New AI Milestone",
            "url": "https://deepmind.google/news/milestone",
            "source": "Wired",
            "date_published": "2024-01-13T08:00:00",
            "summary": "DeepMind announces breakthrough in AI research.",
            "engagement": {
                "upvotes": 2500,
                "comments": 100
            }
        }
    ]


@pytest.fixture
def mock_requests_get():
    """Mock requests.get for testing HTTP requests."""
    with patch('requests.get') as mock_get:
        yield mock_get


@pytest.fixture
def mock_beautifulsoup():
    """Mock BeautifulSoup for testing HTML parsing."""
    with patch('bs4.BeautifulSoup') as mock_soup:
        yield mock_soup


@pytest.fixture
def mock_soup():
    """Create a mock BeautifulSoup object."""
    soup = MagicMock(spec=BeautifulSoup)
    soup.find_all = MagicMock(return_value=[])
    soup.find = MagicMock(return_value=None)
    return soup


@pytest.fixture
def sample_techcrunch_html(fixtures_dir):
    """Load sample TechCrunch HTML from fixtures."""
    html_file = fixtures_dir / "sample_techcrunch.html"
    if html_file.exists():
        return html_file.read_text(encoding='utf-8')
    return ""


@pytest.fixture
def sample_hackernews_html(fixtures_dir):
    """Load sample HackerNews HTML from fixtures."""
    html_file = fixtures_dir / "sample_hackernews.html"
    if html_file.exists():
        return html_file.read_text(encoding='utf-8')
    return ""


@pytest.fixture
def sample_reddit_json(fixtures_dir):
    """Load sample Reddit JSON from fixtures."""
    json_file = fixtures_dir / "sample_reddit.json"
    if json_file.exists():
        with open(json_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}


@pytest.fixture
def db_connection(temp_db_path):
    """Create a test database connection."""
    from src.utils.storage import init_database
    init_database(temp_db_path)
    conn = sqlite3.connect(str(temp_db_path))
    yield conn
    conn.close()
    # Cleanup
    if temp_db_path.exists():
        temp_db_path.unlink()


@pytest.fixture
def empty_articles_db(db_connection):
    """Return path to an empty initialized database."""
    return db_connection.execute("SELECT 1").connection


@pytest.fixture(autouse=True)
def mock_logging():
    """Mock logging to avoid noise in test output."""
    with patch('logging.getLogger'):
        yield


@pytest.fixture
def mock_time():
    """Mock time.time() for consistent testing."""
    with patch('time.time', return_value=1705312800.0):  # Fixed timestamp
        yield


@pytest.fixture
def mock_sleep():
    """Mock time.sleep() to speed up tests."""
    with patch('time.sleep'):
        yield


@pytest.fixture
def mock_robotparser():
    """Mock robotparser for testing robots.txt compliance."""
    with patch('urllib.robotparser.RobotFileParser') as mock_parser:
        mock_instance = MagicMock()
        mock_instance.can_fetch.return_value = True
        mock_instance.read.return_value = None
        mock_parser.return_value = mock_instance
        yield mock_instance

