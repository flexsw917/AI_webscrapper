"""
VentureBeat scraper for AI news articles.

Scrapes articles from: https://venturebeat.com/ai/
Extracts: title, URL, date, summary
"""

import re
from datetime import datetime
from typing import Dict, List, Union
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from src.scrapers.base_scraper import BaseScraper


class VentureBeatScraper(BaseScraper):
    """
    Scraper for VentureBeat AI news articles.
    
    CSS Selectors used:
    - Article container: article.ArticleListing
    - Title: h2.ArticleListing__title a
    - URL: h2.ArticleListing__title a (href attribute)
    - Date: time.ArticleListing__date or span.ArticleListing__date
    - Summary: div.ArticleListing__summary or p.ArticleListing__excerpt
    """
    
    def __init__(self):
        """Initialize VentureBeat scraper."""
        super().__init__(
            source_name="VentureBeat",
            source_url="https://venturebeat.com",
            scrape_frequency=21600  # 6 hours
        )
        self.scrape_url = "https://venturebeat.com/ai/"
    
    def extract_articles(self, soup: BeautifulSoup) -> List[Dict[str, Union[str, int]]]:
        """
        Extract articles from VentureBeat AI page.
        
        Args:
            soup: BeautifulSoup object containing parsed HTML
            
        Returns:
            List of article dictionaries with consistent schema
        """
        articles = []
        
        if not soup:
            self.logger.warning("Empty soup provided to extract_articles")
            return articles
        
        # CSS Selector: article.ArticleListing
        article_blocks = soup.find_all('article', class_='ArticleListing')
        
        if not article_blocks:
            # Try alternative selectors
            article_blocks = soup.find_all('div', class_='ArticleListing')
            if not article_blocks:
                article_blocks = soup.find_all('article')
        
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
        # Title and URL - CSS Selector: h2.ArticleListing__title a
        title_elem = block.find('h2', class_='ArticleListing__title')
        if not title_elem:
            title_elem = block.find('h3', class_='ArticleListing__title')
        if not title_elem:
            title_elem = block.find('h2') or block.find('h3')
        
        title = ""
        url = ""
        if title_elem:
            link = title_elem.find('a')
            if link:
                title = link.get_text(strip=True)
                url = link.get('href', '')
                if url and not url.startswith('http'):
                    url = urljoin(self.source_url, url)
            else:
                # Title might be directly in the element
                title = title_elem.get_text(strip=True)
                link = block.find('a', href=True)
                if link:
                    url = link.get('href', '')
                    if url and not url.startswith('http'):
                        url = urljoin(self.source_url, url)
        
        # Date - CSS Selector: time.ArticleListing__date
        date_published = ""
        time_elem = block.find('time', class_='ArticleListing__date')
        if not time_elem:
            time_elem = block.find('span', class_='ArticleListing__date')
        if not time_elem:
            time_elem = block.find('time')
        
        if time_elem:
            datetime_attr = time_elem.get('datetime', '')
            if datetime_attr:
                date_published = self._parse_date(datetime_attr)
            else:
                date_text = time_elem.get_text(strip=True)
                date_published = self._parse_date(date_text)
        
        # Summary - CSS Selector: div.ArticleListing__summary
        summary = ""
        summary_elem = block.find('div', class_='ArticleListing__summary')
        if not summary_elem:
            summary_elem = block.find('p', class_='ArticleListing__excerpt')
        if not summary_elem:
            summary_elem = block.find('p', class_='excerpt')
        
        if summary_elem:
            summary = summary_elem.get_text(strip=True)
        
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
                '%d %b %Y',
                '%B %d, %Y at %I:%M %p',
                '%b %d, %Y at %I:%M %p'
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
            print()


if __name__ == "__main__":
    scraper = VentureBeatScraper()
    scraper.test_extraction()

