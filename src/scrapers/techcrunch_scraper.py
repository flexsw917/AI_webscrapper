"""
TechCrunch scraper for AI news articles.

Scrapes articles from: https://techcrunch.com/category/artificial-intelligence/
Extracts: title, URL, date, summary, author
"""

import re
from datetime import datetime
from typing import Dict, List, Union
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from src.scrapers.base_scraper import BaseScraper


class TechCrunchScraper(BaseScraper):
    """
    Scraper for TechCrunch AI news articles.
    
    CSS Selectors used:
    - Article container: article.post-block
    - Title: h2.post-block__title a
    - URL: h2.post-block__title a (href attribute)
    - Date: time.post-block__time (datetime attribute)
    - Summary: div.post-block__content
    - Author: span.river-byline__authors a
    """
    
    def __init__(self):
        """Initialize TechCrunch scraper."""
        super().__init__(
            source_name="TechCrunch",
            source_url="https://techcrunch.com",
            scrape_frequency=21600  # 6 hours
        )
        self.scrape_url = "https://techcrunch.com/category/artificial-intelligence/"
    
    def extract_articles(self, soup: BeautifulSoup) -> List[Dict[str, Union[str, int]]]:
        """
        Extract articles from TechCrunch AI category page.
        
        Args:
            soup: BeautifulSoup object containing parsed HTML
            
        Returns:
            List of article dictionaries with consistent schema
        """
        articles = []
        
        if not soup:
            self.logger.warning("Empty soup provided to extract_articles")
            return articles
        
        # CSS Selector: article.post-block
        article_blocks = soup.find_all('article', class_='post-block')
        
        if not article_blocks:
            # Try alternative selector
            article_blocks = soup.find_all('div', class_='post-block')
        
        self.logger.info(f"Found {len(article_blocks)} article blocks")
        
        for block in article_blocks:
            try:
                article = self._extract_single_article(block)
                if article:
                    articles.append(article)
            except Exception as e:
                self.logger.error(f"Error extracting article: {e}")
                continue
        
        self.logger.info(f"Successfully extracted {len(articles)} articles")
        return articles
    
    def _extract_single_article(self, block) -> Dict[str, Union[str, int]]:
        """
        Extract a single article from an article block.
        
        Args:
            block: BeautifulSoup element containing article data
            
        Returns:
            Article dictionary or None if extraction fails
        """
        # Title and URL - CSS Selector: h2.post-block__title a
        title_elem = block.find('h2', class_='post-block__title')
        if not title_elem:
            title_elem = block.find('h3', class_='post-block__title')
        
        title = ""
        url = ""
        if title_elem:
            link = title_elem.find('a')
            if link:
                title = link.get_text(strip=True)
                url = link.get('href', '')
                if url and not url.startswith('http'):
                    url = urljoin(self.source_url, url)
        
        # Date - CSS Selector: time.post-block__time
        date_published = ""
        time_elem = block.find('time', class_='post-block__time')
        if time_elem:
            datetime_attr = time_elem.get('datetime', '')
            if datetime_attr:
                date_published = self._parse_date(datetime_attr)
            else:
                date_text = time_elem.get_text(strip=True)
                date_published = self._parse_date(date_text)
        
        # Summary - CSS Selector: div.post-block__content
        summary = ""
        content_elem = block.find('div', class_='post-block__content')
        if content_elem:
            summary = content_elem.get_text(strip=True)
        
        # Author - CSS Selector: span.river-byline__authors a
        author = ""
        byline_elem = block.find('span', class_='river-byline__authors')
        if not byline_elem:
            byline_elem = block.find('div', class_='river-byline')
        
        if byline_elem:
            author_link = byline_elem.find('a')
            if author_link:
                author = author_link.get_text(strip=True)
        
        # Build article dictionary
        article = {
            "title": title or "",
            "url": url or "",
            "source": self.source_name,
            "date_published": date_published or "",
            "summary": summary or "",
            "engagement": {
                "upvotes": 0,
                "comments": 0
            }
        }
        
        # Add author if available
        if author:
            article["author"] = author
        
        return article
    
    def _parse_date(self, date_str: str) -> str:
        """
        Parse date string to ISO format.
        
        Args:
            date_str: Date string in various formats
            
        Returns:
            ISO format date string (YYYY-MM-DDTHH:MM:SS) or empty string
        """
        if not date_str:
            return ""
        
        try:
            # Try ISO format first
            if 'T' in date_str:
                dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
                return dt.strftime('%Y-%m-%dT%H:%M:%S')
            
            # Try common formats
            formats = [
                '%Y-%m-%d %H:%M:%S',
                '%Y-%m-%d',
                '%B %d, %Y',
                '%b %d, %Y',
                '%d %B %Y',
                '%d %b %Y'
            ]
            
            for fmt in formats:
                try:
                    dt = datetime.strptime(date_str.strip(), fmt)
                    return dt.strftime('%Y-%m-%dT%H:%M:%S')
                except ValueError:
                    continue
            
            self.logger.warning(f"Could not parse date: {date_str}")
            return ""
        except Exception as e:
            self.logger.error(f"Error parsing date '{date_str}': {e}")
            return ""
    
    def test_extraction(self):
        """
        Test method to extract and print first 3 articles.
        """
        print(f"\n{'='*60}")
        print(f"Testing {self.source_name} Scraper")
        print(f"{'='*60}\n")
        
        html = self.get_page(self.scrape_url)
        if not html:
            print("Failed to fetch page")
            return
        
        soup = self.parse_html(html)
        if not soup:
            print("Failed to parse HTML")
            return
        
        articles = self.extract_articles(soup)
        
        print(f"Total articles extracted: {len(articles)}\n")
        print(f"First 3 articles:\n")
        
        for i, article in enumerate(articles[:3], 1):
            print(f"Article {i}:")
            print(f"  Title: {article.get('title', 'N/A')}")
            print(f"  URL: {article.get('url', 'N/A')}")
            print(f"  Date: {article.get('date_published', 'N/A')}")
            print(f"  Summary: {article.get('summary', 'N/A')[:100]}...")
            print(f"  Author: {article.get('author', 'N/A')}")
            print()


if __name__ == "__main__":
    scraper = TechCrunchScraper()
    scraper.test_extraction()

