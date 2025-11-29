"""
Google AI blog scraper for Gemini updates and AI product launches.

Scrapes articles from: https://blog.google/technology/ai/
Extracts: title, URL, date, summary, author, YouTube videos
Flags: priority: high, major announcements
"""

import re
from datetime import datetime
from typing import Dict, List, Optional, Union
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from src.scrapers.base_scraper import BaseScraper


class GoogleAIBlogScraper(BaseScraper):
    """
    Scraper for Google AI blog posts.
    
    Focus: Gemini updates, AI product launches
    Priority: High (Tier 3 - Company Blog)
    
    Features:
    - Detects major announcements
    - Extracts YouTube video URLs
    - Captures author information
    - Flags as high priority
    - Video score boost for announcements
    """
    
    # Keywords that indicate major announcements
    ANNOUNCEMENT_KEYWORDS = [
        "announcing", "introducing", "launching", "releasing",
        "new", "now available", "available today", "we're excited",
        "Gemini", "Bard", "PaLM", "Imagen", "Duet", "Workspace"
    ]
    
    def __init__(self):
        """Initialize Google AI blog scraper."""
        super().__init__(
            source_name="Google AI Blog",
            source_url="https://blog.google",
            scrape_frequency=14400  # 4 hours (high priority)
        )
        self.scrape_url = "https://blog.google/technology/ai/"
    
    def extract_articles(self, soup: BeautifulSoup) -> List[Dict[str, Union[str, int]]]:
        """
        Extract articles from Google AI blog page.
        
        Args:
            soup: BeautifulSoup object containing parsed HTML
            
        Returns:
            List of article dictionaries with consistent schema
        """
        articles = []
        
        if not soup:
            self.logger.warning("Empty soup provided to extract_articles")
            return articles
        
        # Google blog structure - try multiple selectors
        article_blocks = soup.find_all('article')
        if not article_blocks:
            article_blocks = soup.find_all('div', class_=re.compile(r'post|article|blog|card', re.I))
        if not article_blocks:
            # Try link-based extraction
            article_blocks = soup.find_all('a', href=re.compile(r'/technology/ai/'))
        
        self.logger.info(f"Found {len(article_blocks)} potential article blocks")
        
        seen_urls = set()
        
        for block in article_blocks:
            try:
                article = self._extract_single_article(block)
                if article and article.get('url') and article['url'] not in seen_urls:
                    seen_urls.add(article['url'])
                    
                    # Check if major announcement
                    is_major = self.is_major_announcement(article)
                    article['is_major_announcement'] = is_major
                    article['priority'] = 'high'
                    
                    # Extract YouTube videos
                    video_urls = self._extract_youtube_urls(block, article.get('url', ''))
                    if video_urls:
                        article['video_urls'] = video_urls
                        article['has_video'] = True
                    else:
                        article['has_video'] = False
                    
                    # Video score boost for company announcements
                    if is_major:
                        article['video_score_boost'] = 1.5
                    
                    articles.append(article)
            except Exception as e:
                self.logger.error(f"Error extracting article: {e}")
                continue
        
        self.logger.info(f"Successfully extracted {len(articles)} articles")
        return articles
    
    def _extract_single_article(self, block) -> Optional[Dict[str, Union[str, int]]]:
        """
        Extract a single article from a block.
        
        Args:
            block: BeautifulSoup element containing article data
            
        Returns:
            Article dictionary or None if extraction fails
        """
        # Title and URL
        title = ""
        url = ""
        
        # Try various title/link patterns
        title_elem = block.find(['h1', 'h2', 'h3', 'h4'])
        if title_elem:
            link = title_elem.find('a')
            if link:
                title = link.get_text(strip=True)
                url = link.get('href', '')
            else:
                title = title_elem.get_text(strip=True)
                # Look for link in parent or nearby
                parent_link = block.find('a', href=re.compile(r'/technology/ai/'))
                if parent_link:
                    url = parent_link.get('href', '')
        
        # If block is itself a link
        if not url and block.name == 'a':
            url = block.get('href', '')
            title = block.get_text(strip=True)
        
        # Normalize URL
        if url and not url.startswith('http'):
            url = urljoin(self.source_url, url)
        
        if not title or not url:
            return None
        
        # Date
        date_published = ""
        time_elem = block.find('time')
        if time_elem:
            datetime_attr = time_elem.get('datetime', '')
            if datetime_attr:
                date_published = self._parse_date(datetime_attr)
            else:
                date_text = time_elem.get_text(strip=True)
                date_published = self._parse_date(date_text)
        
        # Try to find date in text
        if not date_published:
            date_patterns = [
                r'(\d{4}-\d{2}-\d{2})',
                r'([A-Z][a-z]+ \d{1,2}, \d{4})',
            ]
            block_text = block.get_text()
            for pattern in date_patterns:
                match = re.search(pattern, block_text)
                if match:
                    date_published = self._parse_date(match.group(1))
                    break
        
        # Summary
        summary = ""
        summary_elem = block.find(['p', 'div'], class_=re.compile(r'summary|excerpt|description|snippet', re.I))
        if summary_elem:
            summary = summary_elem.get_text(strip=True)
        else:
            # Get first paragraph
            first_p = block.find('p')
            if first_p:
                summary = first_p.get_text(strip=True)
        
        # Author
        author = ""
        author_elem = block.find(['a', 'span', 'div'], class_=re.compile(r'author|byline|writer', re.I))
        if author_elem:
            author = author_elem.get_text(strip=True)
        else:
            # Try to find "By [Name]" pattern
            by_pattern = r'[Bb]y\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)'
            block_text = block.get_text()
            match = re.search(by_pattern, block_text)
            if match:
                author = match.group(1)
        
        # Build article dictionary
        article = {
            "title": title,
            "url": url,
            "source": self.source_name,
            "date_published": date_published or "",
            "summary": summary or "",
            "priority": "high",
            "engagement": {
                "upvotes": 0,
                "comments": 0
            }
        }
        
        if author:
            article["author"] = author
        
        return article
    
    def is_major_announcement(self, article: Dict[str, Union[str, int]]) -> bool:
        """
        Check if article is a major announcement.
        
        Looks for keywords like "announcing", "introducing", "launching"
        in title and summary.
        
        Args:
            article: Article dictionary with title and summary
            
        Returns:
            True if appears to be major announcement
        """
        title = article.get('title', '').lower()
        summary = article.get('summary', '').lower()
        combined_text = f"{title} {summary}"
        
        # Check for announcement keywords
        for keyword in self.ANNOUNCEMENT_KEYWORDS:
            if keyword.lower() in combined_text:
                return True
        
        return False
    
    def _extract_youtube_urls(self, block, article_url: str) -> List[str]:
        """
        Extract YouTube video URLs from article block or article page.
        
        Args:
            block: BeautifulSoup element
            article_url: URL of the article (for fetching full page if needed)
            
        Returns:
            List of YouTube URLs found
        """
        youtube_urls = []
        
        # YouTube URL patterns
        youtube_patterns = [
            r'youtube\.com/watch\?v=([a-zA-Z0-9_-]+)',
            r'youtu\.be/([a-zA-Z0-9_-]+)',
            r'youtube\.com/embed/([a-zA-Z0-9_-]+)',
        ]
        
        # Search in block
        block_html = str(block)
        for pattern in youtube_patterns:
            matches = re.findall(pattern, block_html)
            for match in matches:
                video_id = match if isinstance(match, str) else match[0]
                full_url = f"https://www.youtube.com/watch?v={video_id}"
                if full_url not in youtube_urls:
                    youtube_urls.append(full_url)
        
        # Check for iframe embeds
        iframes = block.find_all('iframe', src=re.compile(r'youtube', re.I))
        for iframe in iframes:
            src = iframe.get('src', '')
            for pattern in youtube_patterns:
                match = re.search(pattern, src)
                if match:
                    video_id = match.group(1)
                    full_url = f"https://www.youtube.com/watch?v={video_id}"
                    if full_url not in youtube_urls:
                        youtube_urls.append(full_url)
        
        # If no videos found in block, try fetching article page
        if not youtube_urls and article_url:
            try:
                html = self.get_page(article_url)
                if html:
                    article_soup = self.parse_html(html)
                    if article_soup:
                        article_html = str(article_soup)
                        for pattern in youtube_patterns:
                            matches = re.findall(pattern, article_html)
                            for match in matches:
                                video_id = match if isinstance(match, str) else match[0]
                                full_url = f"https://www.youtube.com/watch?v={video_id}"
                                if full_url not in youtube_urls:
                                    youtube_urls.append(full_url)
            except Exception as e:
                self.logger.debug(f"Could not fetch article page for video extraction: {e}")
        
        return youtube_urls
    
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
                '%Y-%m-%dT%H:%M:%S%z',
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
            print(f"  Major Announcement: {article.get('is_major_announcement', False)}")
            print(f"  Priority: {article.get('priority', 'N/A')}")
            print(f"  Videos: {article.get('video_urls', [])}")
            print()


if __name__ == "__main__":
    scraper = GoogleAIBlogScraper()
    scraper.test_extraction()

