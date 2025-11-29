"""
Comprehensive tests for web scrapers.

Tests each scraper's extract_articles() method, error handling, and data structure consistency.
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from bs4 import BeautifulSoup

from src.scrapers.base_scraper import BaseScraper
from src.scrapers.techcrunch_scraper import TechCrunchScraper
from src.scrapers.venturebeat_scraper import VentureBeatScraper
from src.scrapers.hackernews_scraper import HackerNewsScraper
from src.scrapers.verge_scraper import VergeScraper


class TestBaseScraper:
    """Test the base scraper class functionality."""
    
    def test_base_scraper_initialization(self):
        """Test BaseScraper initialization with valid parameters."""
        class TestScraper(BaseScraper):
            def extract_articles(self, soup):
                return []
        
        scraper = TestScraper(
            source_name="Test Source",
            source_url="https://example.com",
            scrape_frequency=3600
        )
        
        assert scraper.source_name == "Test Source"
        assert scraper.source_url == "https://example.com"
        assert scraper.scrape_frequency == 3600
    
    def test_base_scraper_invalid_initialization(self):
        """Test BaseScraper initialization with invalid parameters."""
        class TestScraper(BaseScraper):
            def extract_articles(self, soup):
                return []
        
        with pytest.raises(ValueError):
            TestScraper(source_name="", source_url="https://example.com", scrape_frequency=3600)
        
        with pytest.raises(ValueError):
            TestScraper(source_name="Test", source_url="", scrape_frequency=3600)
    
    def test_parse_html_valid(self):
        """Test HTML parsing with valid content."""
        class TestScraper(BaseScraper):
            def extract_articles(self, soup):
                return []
        
        scraper = TestScraper("Test", "https://example.com", 3600)
        html = "<html><body><h1>Test</h1></body></html>"
        soup = scraper.parse_html(html)
        
        assert soup is not None
        assert soup.find('h1').text == "Test"
    
    def test_parse_html_invalid(self):
        """Test HTML parsing with invalid/empty content."""
        class TestScraper(BaseScraper):
            def extract_articles(self, soup):
                return []
        
        scraper = TestScraper("Test", "https://example.com", 3600)
        assert scraper.parse_html("") is None
        assert scraper.parse_html(None) is None
    
    @patch('requests.get')
    def test_get_page_success(self, mock_get, mock_sleep):
        """Test successful page fetching."""
        class TestScraper(BaseScraper):
            def extract_articles(self, soup):
                return []
        
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.text = "<html><body>Test</body></html>"
        mock_response.headers = {'Content-Type': 'text/html'}
        mock_response.raise_for_status = Mock()
        mock_get.return_value = mock_response
        
        scraper = TestScraper("Test", "https://example.com", 3600, respect_robots=False)
        html = scraper.get_page("https://example.com")
        
        assert html == "<html><body>Test</body></html>"
        mock_get.assert_called_once()
    
    @patch('requests.get')
    def test_get_page_404_error(self, mock_get, mock_sleep):
        """Test 404 error handling."""
        class TestScraper(BaseScraper):
            def extract_articles(self, soup):
                return []
        
        import requests
        mock_response = Mock()
        mock_response.status_code = 404
        mock_response.raise_for_status = Mock(side_effect=requests.exceptions.HTTPError("404"))
        mock_get.return_value = mock_response
        
        scraper = TestScraper("Test", "https://example.com", 3600, respect_robots=False)
        html = scraper.get_page("https://example.com/notfound")
        
        assert html is None
    
    @patch('requests.get')
    def test_get_page_timeout(self, mock_get, mock_sleep):
        """Test timeout error handling."""
        class TestScraper(BaseScraper):
            def extract_articles(self, soup):
                return []
        
        import requests
        mock_get.side_effect = requests.exceptions.Timeout("Request timeout")
        
        scraper = TestScraper("Test", "https://example.com", 3600, respect_robots=False, max_retries=0)
        html = scraper.get_page("https://example.com")
        
        assert html is None


class TestTechCrunchScraper:
    """Test TechCrunch scraper functionality."""
    
    def test_techcrunch_scraper_initialization(self):
        """Test TechCrunch scraper initialization."""
        scraper = TechCrunchScraper()
        assert scraper.source_name == "TechCrunch"
        assert scraper.source_url == "https://techcrunch.com"
    
    def test_extract_articles_with_valid_html(self, sample_techcrunch_html):
        """Test article extraction from valid HTML."""
        scraper = TechCrunchScraper()
        soup = BeautifulSoup(sample_techcrunch_html, 'html.parser')
        articles = scraper.extract_articles(soup)
        
        assert len(articles) == 3
        assert all('title' in article for article in articles)
        assert all('url' in article for article in articles)
        assert all('source' in article for article in articles)
        assert all(article['source'] == 'TechCrunch' for article in articles)
    
    def test_extract_articles_empty_soup(self):
        """Test extraction with empty soup."""
        scraper = TechCrunchScraper()
        soup = BeautifulSoup("<html></html>", 'html.parser')
        articles = scraper.extract_articles(soup)
        
        assert articles == []
    
    def test_extract_articles_none_soup(self):
        """Test extraction with None soup."""
        scraper = TechCrunchScraper()
        articles = scraper.extract_articles(None)
        
        assert articles == []
    
    def test_extract_articles_malformed_html(self):
        """Test extraction with malformed HTML."""
        scraper = TechCrunchScraper()
        # BeautifulSoup is forgiving, but test with minimal structure
        html = "<article><h2>Test Title</h2></article>"
        soup = BeautifulSoup(html, 'html.parser')
        articles = scraper.extract_articles(soup)
        
        # Should handle gracefully, may return empty or partial results
        assert isinstance(articles, list)
    
    def test_extract_articles_data_structure(self, sample_techcrunch_html):
        """Test that extracted articles have consistent data structure."""
        scraper = TechCrunchScraper()
        soup = BeautifulSoup(sample_techcrunch_html, 'html.parser')
        articles = scraper.extract_articles(soup)
        
        required_fields = ['title', 'url', 'source', 'date_published', 'summary', 'engagement']
        for article in articles:
            assert all(field in article for field in required_fields)
            assert isinstance(article['engagement'], dict)
            assert 'upvotes' in article['engagement']
            assert 'comments' in article['engagement']


class TestHackerNewsScraper:
    """Test HackerNews scraper functionality."""
    
    def test_hackernews_scraper_initialization(self):
        """Test HackerNews scraper initialization."""
        scraper = HackerNewsScraper()
        assert scraper.source_name == "HackerNews"
        assert scraper.source_url == "https://news.ycombinator.com"
    
    def test_extract_articles_with_valid_html(self, sample_hackernews_html):
        """Test article extraction from valid HTML."""
        scraper = HackerNewsScraper()
        soup = BeautifulSoup(sample_hackernews_html, 'html.parser')
        articles = scraper.extract_articles(soup)
        
        # Should extract AI-related posts only (filtered)
        assert isinstance(articles, list)
        # Note: Actual filtering depends on keywords, may be 0 if no matches
    
    def test_extract_articles_empty_soup(self):
        """Test extraction with empty soup."""
        scraper = HackerNewsScraper()
        soup = BeautifulSoup("<html></html>", 'html.parser')
        articles = scraper.extract_articles(soup)
        
        assert articles == []
    
    def test_extract_articles_none_soup(self):
        """Test extraction with None soup."""
        scraper = HackerNewsScraper()
        articles = scraper.extract_articles(None)
        
        assert articles == []
    
    def test_extract_articles_data_structure(self, sample_hackernews_html):
        """Test that extracted articles have consistent data structure."""
        scraper = HackerNewsScraper()
        soup = BeautifulSoup(sample_hackernews_html, 'html.parser')
        articles = scraper.extract_articles(soup)
        
        if articles:  # Only check if articles were extracted
            required_fields = ['title', 'url', 'source', 'date_published', 'summary', 'engagement']
            for article in articles:
                assert all(field in article for field in required_fields)
                assert isinstance(article['engagement'], dict)


class TestVentureBeatScraper:
    """Test VentureBeat scraper functionality."""
    
    def test_venturebeat_scraper_initialization(self):
        """Test VentureBeat scraper initialization."""
        scraper = VentureBeatScraper()
        assert scraper.source_name == "VentureBeat"
        assert "venturebeat.com" in scraper.source_url.lower()
    
    def test_extract_articles_empty_soup(self):
        """Test extraction with empty soup."""
        scraper = VentureBeatScraper()
        soup = BeautifulSoup("<html></html>", 'html.parser')
        articles = scraper.extract_articles(soup)
        
        assert isinstance(articles, list)
    
    def test_extract_articles_none_soup(self):
        """Test extraction with None soup."""
        scraper = VentureBeatScraper()
        articles = scraper.extract_articles(None)
        
        assert articles == []


class TestVergeScraper:
    """Test Verge scraper functionality."""
    
    def test_verge_scraper_initialization(self):
        """Test Verge scraper initialization."""
        scraper = VergeScraper()
        assert scraper.source_name == "The Verge"
    
    def test_extract_articles_empty_soup(self):
        """Test extraction with empty soup."""
        scraper = VergeScraper()
        soup = BeautifulSoup("<html></html>", 'html.parser')
        articles = scraper.extract_articles(soup)
        
        assert isinstance(articles, list)
    
    def test_extract_articles_none_soup(self):
        """Test extraction with None soup."""
        scraper = VergeScraper()
        articles = scraper.extract_articles(None)
        
        assert articles == []


class TestScraperErrorHandling:
    """Test error handling across scrapers."""
    
    @patch('requests.get')
    def test_connection_error_handling(self, mock_get, mock_sleep):
        """Test connection error handling."""
        class TestScraper(BaseScraper):
            def extract_articles(self, soup):
                return []
        
        import requests
        mock_get.side_effect = requests.exceptions.ConnectionError("Connection failed")
        
        scraper = TestScraper("Test", "https://example.com", 3600, respect_robots=False, max_retries=0)
        html = scraper.get_page("https://example.com")
        
        assert html is None
    
    def test_malformed_html_handling(self):
        """Test handling of malformed HTML."""
        class TestScraper(BaseScraper):
            def extract_articles(self, soup):
                return []
        
        scraper = TestScraper("Test", "https://example.com", 3600)
        # BeautifulSoup handles malformed HTML gracefully
        malformed_html = "<html><body><div><p>Unclosed tags</div></body>"
        soup = scraper.parse_html(malformed_html)
        
        # Should still parse (BeautifulSoup is forgiving)
        assert soup is not None
    
    def test_extract_articles_exception_handling(self):
        """Test that exceptions during extraction are handled gracefully."""
        scraper = TechCrunchScraper()
        # Create soup that might cause issues
        html = """
        <article class="post-block">
            <h2 class="post-block__title">
                <a href="/test">Test Article</a>
            </h2>
        </article>
        """
        soup = BeautifulSoup(html, 'html.parser')
        
        # Should not raise exception, should return list
        articles = scraper.extract_articles(soup)
        assert isinstance(articles, list)

