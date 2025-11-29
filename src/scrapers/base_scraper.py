"""
Base scraper class for web scraping with ethical best practices.

This module provides a robust foundation for building web scrapers that follow
ethical guidelines, including robots.txt compliance, rate limiting, and proper
error handling.

Example usage:
    ```python
    from src.scrapers.base_scraper import BaseScraper
    
    class MySiteScraper(BaseScraper):
        def extract_articles(self, soup):
            # Implement your article extraction logic
            articles = []
            # ... your code here
            return articles
    
    scraper = MySiteScraper(
        source_name="Example News",
        source_url="https://example.com",
        scrape_frequency=3600
    )
    
    # Check if scraping is allowed
    if scraper.check_robots_txt():
        # Fetch and parse a page
        html = scraper.get_page("https://example.com/news")
        soup = scraper.parse_html(html)
        
        # Extract articles (implemented in subclass)
        articles = scraper.extract_articles(soup)
        
        # Save to JSON
        scraper.save_to_json(articles, "output/")
    ```
"""

import json
import logging
import random
import time
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Optional, Union
from urllib import robotparser
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup


class BaseScraper(ABC):
    """
    Base scraper class providing common functionality for web scraping.
    
    This class implements ethical scraping practices including:
    - Robots.txt compliance
    - Rate limiting
    - User-Agent rotation
    - Retry logic with exponential backoff
    - Comprehensive error handling and logging
    
    Attributes:
        source_name (str): Name of the news source being scraped
        source_url (str): Base URL of the news source
        scrape_frequency (int): Frequency of scraping in seconds
        logger (logging.Logger): Logger instance for this scraper
        robots_parser (Optional[robotparser.RobotFileParser]): Parser for robots.txt
        user_agents (List[str]): List of user agents for rotation
        request_delay (float): Delay between requests in seconds (default: 2-3)
        request_timeout (int): Timeout for requests in seconds (default: 10)
        max_retries (int): Maximum number of retry attempts (default: 3)
        last_request_time (float): Timestamp of last request for rate limiting
    """
    
    # User-Agent rotation pool (at least 3 different agents)
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15"
    ]
    
    def __init__(
        self,
        source_name: str,
        source_url: str,
        scrape_frequency: int,
        request_delay: float = None,
        request_timeout: int = 10,
        max_retries: int = 3,
        respect_robots: bool = True
    ) -> None:
        """
        Initialize the base scraper.
        
        Args:
            source_name: Name of the news source (e.g., "TechCrunch")
            source_url: Base URL of the news source (e.g., "https://techcrunch.com")
            scrape_frequency: How often to scrape in seconds (e.g., 3600 for hourly)
            request_delay: Delay between requests in seconds. If None, uses random 2-3s delay
            request_timeout: Timeout for HTTP requests in seconds (default: 10)
            max_retries: Maximum number of retry attempts for failed requests (default: 3)
            respect_robots: Whether to check and respect robots.txt (default: True)
        
        Raises:
            ValueError: If source_name or source_url is empty
        """
        if not source_name or not source_name.strip():
            raise ValueError("source_name cannot be empty")
        if not source_url or not source_url.strip():
            raise ValueError("source_url cannot be empty")
        
        self.source_name = source_name.strip()
        self.source_url = source_url.rstrip('/')
        self.scrape_frequency = scrape_frequency
        self.request_delay = request_delay if request_delay is not None else random.uniform(2.0, 3.0)
        self.request_timeout = request_timeout
        self.max_retries = max_retries
        self.respect_robots = respect_robots
        
        # Setup logging
        self.logger = logging.getLogger(f"{__name__}.{self.source_name}")
        
        # Robots.txt parser
        self.robots_parser: Optional[robotparser.RobotFileParser] = None
        if self.respect_robots:
            self._initialize_robots_parser()
        
        # Rate limiting
        self.last_request_time: float = 0.0
        
        # Current user agent (will be rotated)
        self.current_user_agent: str = random.choice(self.USER_AGENTS)
        
        self.logger.info(
            f"Initialized scraper for {self.source_name} at {self.source_url} "
            f"(frequency: {self.scrape_frequency}s, delay: {self.request_delay:.2f}s)"
        )
    
    def _initialize_robots_parser(self) -> None:
        """
        Initialize the robots.txt parser for the source URL.
        
        This method fetches and parses the robots.txt file from the source domain.
        """
        try:
            parsed_url = urlparse(self.source_url)
            robots_url = f"{parsed_url.scheme}://{parsed_url.netloc}/robots.txt"
            
            self.robots_parser = robotparser.RobotFileParser()
            self.robots_parser.set_url(robots_url)
            
            # Fetch and read robots.txt
            self.robots_parser.read()
            
            self.logger.info(f"Successfully loaded robots.txt from {robots_url}")
        except Exception as e:
            self.logger.warning(f"Failed to load robots.txt: {e}. Continuing without robots.txt compliance.")
            self.robots_parser = None
    
    def _rotate_user_agent(self) -> str:
        """
        Rotate to a different user agent.
        
        Returns:
            str: A new user agent string from the pool
        """
        # Select a different user agent (avoid immediate reuse)
        available_agents = [ua for ua in self.USER_AGENTS if ua != self.current_user_agent]
        if not available_agents:
            available_agents = self.USER_AGENTS
        
        self.current_user_agent = random.choice(available_agents)
        return self.current_user_agent
    
    def _get_headers(self) -> Dict[str, str]:
        """
        Get HTTP headers for requests with current user agent.
        
        Returns:
            Dict[str, str]: Dictionary of HTTP headers
        """
        return {
            "User-Agent": self.current_user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1",
        }
    
    def _rate_limit(self) -> None:
        """
        Implement rate limiting by waiting if necessary.
        
        This ensures that requests are not made too frequently, respecting
        the configured delay between requests.
        """
        current_time = time.time()
        time_since_last_request = current_time - self.last_request_time
        
        if time_since_last_request < self.request_delay:
            sleep_time = self.request_delay - time_since_last_request
            self.logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
            time.sleep(sleep_time)
        
        self.last_request_time = time.time()
    
    def check_robots_txt(self, url: Optional[str] = None) -> bool:
        """
        Verify if scraping the given URL is allowed by robots.txt.
        
        Args:
            url: URL to check. If None, checks the base source_url
        
        Returns:
            bool: True if scraping is allowed, False otherwise. Returns True
                  if robots.txt is not being respected or unavailable.
        """
        if not self.respect_robots or self.robots_parser is None:
            return True
        
        url_to_check = url if url else self.source_url
        
        try:
            # Rotate user agent periodically
            if random.random() < 0.3:  # 30% chance to rotate
                self._rotate_user_agent()
            
            user_agent = self.current_user_agent.split('/')[0]  # Extract browser name
            is_allowed = self.robots_parser.can_fetch(user_agent, url_to_check)
            
            if not is_allowed:
                self.logger.warning(f"robots.txt disallows scraping: {url_to_check}")
            
            return is_allowed
        except Exception as e:
            self.logger.error(f"Error checking robots.txt: {e}. Allowing request.")
            return True
    
    def get_page(
        self,
        url: str,
        retry_count: int = 0,
        **kwargs
    ) -> Optional[str]:
        """
        Fetch a web page with error handling, rate limiting, and retry logic.
        
        This method implements:
        - Rate limiting between requests
        - User-Agent rotation
        - Request timeout handling
        - Retry logic with exponential backoff
        - Comprehensive error handling
        
        Args:
            url: URL to fetch
            retry_count: Internal counter for retry attempts (used recursively)
            **kwargs: Additional arguments to pass to requests.get()
        
        Returns:
            str: HTML content of the page, or None if all retries failed
        
        Example:
            ```python
            html = scraper.get_page("https://example.com/news")
            if html:
                soup = scraper.parse_html(html)
            ```
        """
        # Check robots.txt if enabled
        if not self.check_robots_txt(url):
            self.logger.warning(f"Skipping {url} - not allowed by robots.txt")
            return None
        
        # Apply rate limiting
        self._rate_limit()
        
        # Rotate user agent occasionally
        if random.random() < 0.2:  # 20% chance per request
            self._rotate_user_agent()
        
        # Prepare headers
        headers = self._get_headers()
        if 'headers' in kwargs:
            headers.update(kwargs['headers'])
        kwargs['headers'] = headers
        
        # Set timeout if not specified
        if 'timeout' not in kwargs:
            kwargs['timeout'] = self.request_timeout
        
        try:
            self.logger.debug(f"Fetching URL (attempt {retry_count + 1}/{self.max_retries + 1}): {url}")
            response = requests.get(url, **kwargs)
            response.raise_for_status()
            
            # Check if response is HTML
            content_type = response.headers.get('Content-Type', '').lower()
            if 'text/html' not in content_type:
                self.logger.warning(f"Unexpected content type for {url}: {content_type}")
            
            self.logger.info(f"Successfully fetched {url} (status: {response.status_code})")
            return response.text
            
        except requests.exceptions.Timeout:
            self.logger.error(f"Request timeout for {url} after {self.request_timeout}s")
            return self._retry_request(url, retry_count, "timeout", **kwargs)
            
        except requests.exceptions.ConnectionError as e:
            self.logger.error(f"Connection error for {url}: {e}")
            return self._retry_request(url, retry_count, "connection_error", **kwargs)
            
        except requests.exceptions.HTTPError as e:
            status_code = e.response.status_code if e.response else None
            
            # Don't retry for client errors (4xx) except 429 (Too Many Requests)
            if status_code and 400 <= status_code < 500 and status_code != 429:
                self.logger.error(f"HTTP {status_code} error for {url}: {e}")
                return None
            
            self.logger.warning(f"HTTP error for {url}: {e}")
            return self._retry_request(url, retry_count, "http_error", **kwargs)
            
        except requests.exceptions.RequestException as e:
            self.logger.error(f"Request exception for {url}: {e}")
            return self._retry_request(url, retry_count, "request_exception", **kwargs)
            
        except Exception as e:
            self.logger.error(f"Unexpected error fetching {url}: {e}")
            return None
    
    def _retry_request(
        self,
        url: str,
        retry_count: int,
        error_type: str,
        **kwargs
    ) -> Optional[str]:
        """
        Retry a failed request with exponential backoff.
        
        Args:
            url: URL to retry
            retry_count: Current retry attempt number
            error_type: Type of error that occurred
            **kwargs: Arguments to pass to get_page()
        
        Returns:
            str: HTML content if successful, None otherwise
        """
        if retry_count >= self.max_retries:
            self.logger.error(
                f"Max retries ({self.max_retries}) exceeded for {url}. "
                f"Last error type: {error_type}"
            )
            return None
        
        # Exponential backoff: wait 2^retry_count seconds
        backoff_time = (2 ** retry_count) + random.uniform(0, 1)
        self.logger.info(
            f"Retrying {url} after {backoff_time:.2f}s "
            f"(attempt {retry_count + 1}/{self.max_retries})"
        )
        
        time.sleep(backoff_time)
        
        # Rotate user agent on retry
        self._rotate_user_agent()
        
        return self.get_page(url, retry_count=retry_count + 1, **kwargs)
    
    def parse_html(self, html_content: str, parser: str = "html.parser") -> Optional[BeautifulSoup]:
        """
        Parse HTML content using BeautifulSoup.
        
        Args:
            html_content: HTML content string to parse
            parser: Parser to use (default: "html.parser", can use "lxml" if available)
        
        Returns:
            BeautifulSoup: Parsed BeautifulSoup object, or None if parsing fails
        
        Example:
            ```python
            soup = scraper.parse_html(html_content)
            if soup:
                title = soup.find('title')
            ```
        """
        if not html_content:
            self.logger.warning("Empty HTML content provided for parsing")
            return None
        
        try:
            soup = BeautifulSoup(html_content, parser)
            self.logger.debug("Successfully parsed HTML content")
            return soup
        except Exception as e:
            self.logger.error(f"Error parsing HTML: {e}")
            return None
    
    @abstractmethod
    def extract_articles(self, soup: BeautifulSoup) -> List[Dict[str, Union[str, int]]]:
        """
        Extract articles from parsed HTML.
        
        This is an abstract method that must be implemented by subclasses.
        Each subclass should implement site-specific article extraction logic.
        
        Args:
            soup: BeautifulSoup object containing parsed HTML
        
        Returns:
            List[Dict[str, Union[str, int]]]: List of article dictionaries.
                Each article should contain at minimum:
                - title: Article title
                - url: Article URL
                - published_date: Publication date (ISO format or timestamp)
                - content: Article content/summary (optional)
        
        Raises:
            NotImplementedError: Must be implemented by subclasses
        
        Example implementation:
            ```python
            def extract_articles(self, soup):
                articles = []
                for article_tag in soup.find_all('article'):
                    article = {
                        'title': article_tag.find('h2').text.strip(),
                        'url': article_tag.find('a')['href'],
                        'published_date': article_tag.find('time')['datetime'],
                        'source': self.source_name
                    }
                    articles.append(article)
                return articles
            ```
        """
        raise NotImplementedError(
            "Subclasses must implement the extract_articles method"
        )
    
    def save_to_json(
        self,
        articles: List[Dict[str, Union[str, int]]],
        output_dir: Union[str, Path],
        filename: Optional[str] = None
    ) -> Optional[Path]:
        """
        Save scraped articles to a JSON file.
        
        Args:
            articles: List of article dictionaries to save
            output_dir: Directory to save the JSON file
            filename: Optional filename. If None, uses timestamp-based name
        
        Returns:
            Path: Path to the saved JSON file, or None if save failed
        
        Example:
            ```python
            articles = scraper.extract_articles(soup)
            output_path = scraper.save_to_json(articles, "output/")
            ```
        """
        if not articles:
            self.logger.warning("No articles to save")
            return None
        
        try:
            output_path = Path(output_dir)
            output_path.mkdir(parents=True, exist_ok=True)
            
            # Generate filename if not provided
            if filename is None:
                timestamp = int(time.time())
                safe_source_name = "".join(
                    c if c.isalnum() or c in (' ', '-', '_') else '_'
                    for c in self.source_name
                ).strip().replace(' ', '_')
                filename = f"{safe_source_name}_{timestamp}.json"
            
            file_path = output_path / filename
            
            # Prepare data to save
            data = {
                "source": self.source_name,
                "source_url": self.source_url,
                "scraped_at": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime()),
                "article_count": len(articles),
                "articles": articles
            }
            
            # Write JSON file
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            self.logger.info(
                f"Saved {len(articles)} articles to {file_path}"
            )
            return file_path
            
        except Exception as e:
            self.logger.error(f"Error saving articles to JSON: {e}")
            return None

