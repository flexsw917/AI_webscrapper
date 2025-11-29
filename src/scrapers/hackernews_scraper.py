"""
HackerNews scraper for AI-related posts.

Scrapes articles from: https://news.ycombinator.com/
Extracts: title, URL, points (upvotes), comments count
Filters: Only posts with AI-related keywords in title
"""

import re
from datetime import datetime
from typing import Dict, List, Union
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from src.scrapers.base_scraper import BaseScraper
from src.config.keywords import HIGH_VALUE_KEYWORDS, MEDIUM_VALUE_KEYWORDS


class HackerNewsScraper(BaseScraper):
    """
    Scraper for HackerNews AI-related posts.
    
    CSS Selectors used:
    - Post container: tr.athing
    - Title: span.titleline a
    - URL: span.titleline a (href attribute)
    - Points: span.score (extract number)
    - Comments: a[href*="item?id="] (extract number from text)
    
    XPath alternative:
    - //tr[@class="athing"] for post rows
    """
    
    def __init__(self):
        """Initialize HackerNews scraper."""
        super().__init__(
            source_name="HackerNews",
            source_url="https://news.ycombinator.com",
            scrape_frequency=21600  # 6 hours
        )
        self.scrape_url = "https://news.ycombinator.com/"
        
        # Combine keywords for filtering
        self.ai_keywords = [kw.lower() for kw in HIGH_VALUE_KEYWORDS + MEDIUM_VALUE_KEYWORDS]
    
    def extract_articles(self, soup: BeautifulSoup) -> List[Dict[str, Union[str, int]]]:
        """
        Extract AI-related articles from HackerNews homepage.
        
        Args:
            soup: BeautifulSoup object containing parsed HTML
            
        Returns:
            List of article dictionaries with consistent schema (filtered for AI keywords)
        """
        articles = []
        
        if not soup:
            self.logger.warning("Empty soup provided to extract_articles")
            return articles
        
        # CSS Selector: tr.athing (HackerNews uses table rows for posts)
        post_rows = soup.find_all('tr', class_='athing')
        
        self.logger.info(f"Found {len(post_rows)} post rows")
        
        for row in post_rows:
            try:
                article = self._extract_single_post(row, soup)
                if article and self._is_ai_related(article.get('title', '')):
                    articles.append(article)
            except Exception as e:
                self.logger.error(f"Error extracting post: {e}")
                continue
        
        self.logger.info(f"Successfully extracted {len(articles)} AI-related articles")
        return articles
    
    def _extract_single_post(self, row, soup: BeautifulSoup) -> Dict[str, Union[str, int]]:
        """
        Extract a single post from a table row.
        
        Args:
            row: BeautifulSoup element containing post data (tr.athing)
            soup: Full BeautifulSoup object to find sibling row for metadata
            
        Returns:
            Article dictionary or None if extraction fails
        """
        # Title and URL - CSS Selector: span.titleline a
        title_elem = row.find('span', class_='titleline')
        if not title_elem:
            title_elem = row.find('a', class_='titlelink')
        
        title = ""
        url = ""
        if title_elem:
            link = title_elem.find('a')
            if not link:
                link = title_elem if title_elem.name == 'a' else None
            
            if link:
                title = link.get_text(strip=True)
                url = link.get('href', '')
                if url and not url.startswith('http'):
                    # HackerNews internal links
                    if url.startswith('item?id='):
                        url = urljoin(self.source_url, url)
                    else:
                        url = urljoin(self.source_url, url)
        
        # Get post ID to find metadata row
        post_id = row.get('id', '')
        
        # Points and comments are in the next sibling row
        points = 0
        comments = 0
        date_published = ""
        
        if post_id:
            # Find the metadata row (next tr after athing)
            metadata_row = row.find_next_sibling('tr')
            if metadata_row:
                # Points - CSS Selector: span.score
                score_elem = metadata_row.find('span', class_='score')
                if score_elem:
                    score_text = score_elem.get_text(strip=True)
                    # Extract number from "123 points"
                    match = re.search(r'(\d+)', score_text)
                    if match:
                        points = int(match.group(1))
                
                # Comments - CSS Selector: a[href*="item?id="]
                comments_links = metadata_row.find_all('a', href=re.compile(r'item\?id='))
                for link in comments_links:
                    link_text = link.get_text(strip=True)
                    # Extract number from "123 comments" or "discuss"
                    if 'comment' in link_text.lower():
                        match = re.search(r'(\d+)', link_text)
                        if match:
                            comments = int(match.group(1))
                        elif 'discuss' in link_text.lower():
                            comments = 0
                        break
                
                # Date - CSS Selector: span.age
                age_elem = metadata_row.find('span', class_='age')
                if age_elem:
                    title_attr = age_elem.get('title', '')
                    if title_attr:
                        date_published = self._parse_date(title_attr)
        
        # Build article dictionary
        article = {
            "title": title or "",
            "url": url or "",
            "source": self.source_name,
            "date_published": date_published or "",
            "summary": "",  # HackerNews doesn't have summaries
            "engagement": {
                "upvotes": points,
                "comments": comments
            }
        }
        
        return article
    
    def _is_ai_related(self, title: str) -> bool:
        """
        Check if title contains AI-related keywords.
        
        Args:
            title: Article title to check
            
        Returns:
            True if title contains AI keywords, False otherwise
        """
        if not title:
            return False
        
        title_lower = title.lower()
        
        # Check against all AI keywords
        for keyword in self.ai_keywords:
            if keyword in title_lower:
                return True
        
        return False
    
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
        
        print(f"Total AI-related posts: {len(articles)}\n")
        print(f"First 3 articles:\n")
        
        for i, article in enumerate(articles[:3], 1):
            print(f"Article {i}:")
            print(f"  Title: {article.get('title', 'N/A')}")
            print(f"  URL: {article.get('url', 'N/A')}")
            print(f"  Date: {article.get('date_published', 'N/A')}")
            print(f"  Points: {article.get('engagement', {}).get('upvotes', 0)}")
            print(f"  Comments: {article.get('engagement', {}).get('comments', 0)}")
            print()


if __name__ == "__main__":
    scraper = HackerNewsScraper()
    scraper.test_extraction()

