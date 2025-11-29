# Adding New Sources

This guide explains how to add a new scraper to the AI News WebCrawler project.

## Table of Contents

- [Overview](#overview)
- [Step 1: Add Source Configuration](#step-1-add-source-configuration)
- [Step 2: Create Scraper Class](#step-2-create-scraper-class)
- [Step 3: Register Scraper](#step-3-register-scraper)
- [Step 4: Test Your Scraper](#step-4-test-your-scraper)
- [Best Practices](#best-practices)
- [Troubleshooting](#troubleshooting)

## Overview

Adding a new source involves:
1. Adding source configuration to `src/config/sources.py`
2. Creating a scraper class in `src/scrapers/`
3. Registering the scraper in the main application
4. Testing the scraper

## Step 1: Add Source Configuration

Edit `src/config/sources.py` and add your source to the appropriate tier list.

### Example: Adding a New Tier 2 Source

```python
# In TIER_2_SOURCES list
{
    "name": "Your Source Name",
    "base_url": "https://example.com",
    "rss_feeds": [
        "https://example.com/feed/rss",
        "https://example.com/ai/feed/rss",
    ],
    "type": "rss",  # or "reddit", "api"
    "priority": 2,
    "rate_limit": 1.5,  # seconds between requests
}
```

### Configuration Fields

- **name**: Display name for the source (must be unique)
- **base_url**: Base URL of the website
- **rss_feeds**: List of RSS feed URLs (if applicable)
- **type**: Source type (`"rss"`, `"reddit"`, or `"api"`)
- **priority**: Tier number (1, 2, or 3)
- **rate_limit**: Delay in seconds between requests

## Step 2: Create Scraper Class

Create a new file in `src/scrapers/` named `your_source_scraper.py`.

### Template

```python
"""
Scraper for Your Source Name.

This scraper extracts articles from example.com.
"""

import logging
from typing import Dict, List, Union
from bs4 import BeautifulSoup

from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class YourSourceScraper(BaseScraper):
    """
    Scraper for Your Source Name.
    
    Extracts articles from the main page or specific RSS feed.
    """
    
    def __init__(self):
        """Initialize the scraper."""
        super().__init__(
            source_name="Your Source Name",
            source_url="https://example.com",
            scrape_frequency=3600,  # Scrape every hour
            request_delay=2.0,  # 2 seconds between requests
            request_timeout=30,
            max_retries=3,
            respect_robots=True
        )
        
        # URL to scrape (can be overridden)
        self.scrape_url = "https://example.com/latest"
    
    def extract_articles(self, soup: BeautifulSoup) -> List[Dict[str, Union[str, int]]]:
        """
        Extract articles from parsed HTML.
        
        This method must be implemented by all scrapers.
        It should return a list of article dictionaries.
        
        Args:
            soup: BeautifulSoup object containing parsed HTML
            
        Returns:
            List of article dictionaries, each containing:
            - title (required): Article title
            - url (required): Article URL (absolute)
            - published_date (optional): Publication date (ISO format)
            - summary (optional): Article summary/excerpt
            - engagement (optional): Dict with 'upvotes' and 'comments'
        """
        articles = []
        
        try:
            # Find article containers
            # Adjust selectors based on the website's HTML structure
            article_elements = soup.select('article, .article, .post, .news-item')
            
            for element in article_elements:
                try:
                    # Extract title
                    title_elem = element.select_one('h2, h3, .title, .headline')
                    if not title_elem:
                        continue
                    
                    title = title_elem.get_text(strip=True)
                    if not title:
                        continue
                    
                    # Extract URL
                    link_elem = element.select_one('a')
                    if not link_elem:
                        continue
                    
                    url = link_elem.get('href', '')
                    if not url:
                        continue
                    
                    # Make URL absolute if relative
                    if url.startswith('/'):
                        from urllib.parse import urljoin
                        url = urljoin(self.source_url, url)
                    
                    # Extract published date
                    date_elem = element.select_one('time, .date, .published')
                    published_date = None
                    if date_elem:
                        # Try to get datetime attribute first
                        published_date = date_elem.get('datetime') or date_elem.get_text(strip=True)
                    
                    # Extract summary
                    summary_elem = element.select_one('.summary, .excerpt, .description, p')
                    summary = summary_elem.get_text(strip=True) if summary_elem else None
                    
                    # Build article dictionary
                    article = {
                        'title': title,
                        'url': url,
                    }
                    
                    if published_date:
                        article['published_date'] = published_date
                    
                    if summary:
                        article['summary'] = summary[:500]  # Limit summary length
                    
                    articles.append(article)
                    
                except Exception as e:
                    logger.warning(f"Error extracting article: {e}")
                    continue
            
            logger.info(f"Extracted {len(articles)} articles from {self.source_name}")
            return articles
            
        except Exception as e:
            logger.error(f"Error extracting articles: {e}", exc_info=True)
            return []
```

### Key Points

1. **Inherit from BaseScraper**: Your class must inherit from `BaseScraper`
2. **Implement extract_articles()**: This is the only required method
3. **Use CSS selectors**: BeautifulSoup supports CSS selectors via `.select()` and `.select_one()`
4. **Handle errors**: Wrap extraction logic in try-except blocks
5. **Return proper format**: Articles must have at least `title` and `url`

### Common Selectors

Different websites use different HTML structures. Here are common patterns:

```python
# Article containers
article_elements = soup.select('article')
article_elements = soup.select('.article, .post, .news-item')
article_elements = soup.select('div[class*="article"]')

# Titles
title = element.select_one('h2, h3, .title, .headline').get_text(strip=True)

# Links
link = element.select_one('a').get('href')

# Dates
date = element.select_one('time').get('datetime')
date = element.select_one('.date').get_text(strip=True)

# Summaries
summary = element.select_one('.summary, .excerpt, p').get_text(strip=True)
```

## Step 3: Register Scraper

Register your scraper in two places:

### 1. Import in `src/scrapers/__init__.py`

```python
from .your_source_scraper import YourSourceScraper

__all__ = [
    # ... existing scrapers ...
    'YourSourceScraper',
]
```

### 2. Add to Scraper Mapping

In `src/main.py` and `src/utils/scheduler.py`, add to `SCRAPER_CLASSES`:

```python
SCRAPER_CLASSES = {
    # ... existing mappings ...
    "Your Source Name": YourSourceScraper,
}
```

**Important**: The key must match the `name` field in your source configuration exactly.

## Step 4: Test Your Scraper

### Manual Testing

1. **Test scraping without saving**:
   ```bash
   python src/main.py --test --source "Your Source Name"
   ```

2. **Test with verbose logging**:
   ```bash
   python src/main.py --test --source "Your Source Name" --verbose
   ```

3. **Test actual scraping**:
   ```bash
   python src/main.py --manual --source "Your Source Name"
   ```

### Unit Testing

Create a test file `tests/test_your_source_scraper.py`:

```python
import pytest
from src.scrapers.your_source_scraper import YourSourceScraper
from tests.fixtures.sample_html import get_sample_html

def test_scraper_initialization():
    """Test scraper can be instantiated."""
    scraper = YourSourceScraper()
    assert scraper.source_name == "Your Source Name"
    assert scraper.source_url == "https://example.com"

def test_extract_articles():
    """Test article extraction."""
    scraper = YourSourceScraper()
    html = get_sample_html("your_source.html")
    soup = scraper.parse_html(html)
    articles = scraper.extract_articles(soup)
    
    assert len(articles) > 0
    assert all('title' in article for article in articles)
    assert all('url' in article for article in articles)

def test_url_normalization():
    """Test URLs are absolute."""
    scraper = YourSourceScraper()
    html = get_sample_html("your_source.html")
    soup = scraper.parse_html(html)
    articles = scraper.extract_articles(soup)
    
    for article in articles:
        assert article['url'].startswith('http')
```

### Debugging Tips

1. **Inspect HTML structure**:
   ```python
   html = scraper.get_page(scraper.scrape_url)
   soup = scraper.parse_html(html)
   
   # Print HTML structure
   print(soup.prettify())
   
   # Test selectors
   print(soup.select('article'))
   ```

2. **Check extracted articles**:
   ```python
   articles = scraper.extract_articles(soup)
   for article in articles[:3]:  # First 3
       print(article)
   ```

3. **Enable verbose logging**:
   ```python
   import logging
   logging.basicConfig(level=logging.DEBUG)
   ```

## Best Practices

### 1. Respect Rate Limits

- Use appropriate `request_delay` values
- Check robots.txt compliance
- Don't scrape too frequently

### 2. Handle Edge Cases

- Missing elements (title, URL, date)
- Relative URLs (convert to absolute)
- Invalid dates (handle gracefully)
- Empty results (return empty list)

### 3. Error Handling

```python
try:
    # Extraction logic
except AttributeError as e:
    logger.warning(f"Missing element: {e}")
    continue
except Exception as e:
    logger.error(f"Unexpected error: {e}")
    continue
```

### 4. URL Normalization

Always make URLs absolute:

```python
from urllib.parse import urljoin

# Relative URL
url = "/article/123"

# Make absolute
absolute_url = urljoin(self.source_url, url)
# Result: "https://example.com/article/123"
```

### 5. Date Parsing

Handle various date formats:

```python
from datetime import datetime

def parse_date(date_str):
    """Parse various date formats."""
    formats = [
        '%Y-%m-%dT%H:%M:%S',
        '%Y-%m-%d',
        '%B %d, %Y',
        '%b %d, %Y',
    ]
    
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt).isoformat()
        except ValueError:
            continue
    
    return None
```

### 6. Summary Extraction

Limit summary length:

```python
summary = element.get_text(strip=True)
if summary:
    article['summary'] = summary[:500]  # Limit to 500 chars
```

### 7. Logging

Use appropriate log levels:

```python
logger.debug("Detailed debugging info")
logger.info("General information")
logger.warning("Non-critical issues")
logger.error("Errors that need attention")
```

## Troubleshooting

### Common Issues

#### 1. No Articles Extracted

**Problem**: Scraper runs but returns 0 articles

**Solutions**:
- Check if selectors match the HTML structure
- Inspect the actual HTML: `print(soup.prettify())`
- Test selectors: `soup.select('your-selector')`
- Check if website requires JavaScript (scraper doesn't execute JS)

#### 2. Wrong Data Extracted

**Problem**: Extracted titles/URLs are incorrect

**Solutions**:
- Refine CSS selectors
- Add more specific selectors
- Check for nested elements
- Use `get_text(strip=True)` to clean text

#### 3. Relative URLs

**Problem**: URLs are relative (e.g., `/article/123`)

**Solution**: Use `urljoin()` to make absolute:
```python
from urllib.parse import urljoin
absolute_url = urljoin(self.source_url, relative_url)
```

#### 4. Date Parsing Errors

**Problem**: Dates not parsed correctly

**Solution**: Handle multiple formats:
```python
def parse_date(date_str):
    # Try multiple formats
    for fmt in ['%Y-%m-%d', '%B %d, %Y', ...]:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    return None
```

#### 5. Rate Limiting

**Problem**: Getting 429 errors or blocked

**Solutions**:
- Increase `request_delay` in source config
- Check robots.txt compliance
- Reduce scraping frequency
- Use different user agents

### Getting Help

1. **Check existing scrapers**: Look at `techcrunch_scraper.py` or `verge_scraper.py` for examples
2. **Review logs**: Check `logs/crawler.log` for detailed error messages
3. **Test selectors**: Use browser DevTools to test CSS selectors
4. **Ask for help**: Open an issue on GitHub with:
   - Source URL
   - HTML structure (relevant part)
   - Your scraper code
   - Error messages

## Example: Complete Scraper

Here's a complete example for a fictional news site:

```python
"""
Scraper for Example News.
"""

import logging
from typing import Dict, List, Union
from urllib.parse import urljoin
from bs4 import BeautifulSoup

from .base_scraper import BaseScraper

logger = logging.getLogger(__name__)


class ExampleNewsScraper(BaseScraper):
    """Scraper for Example News."""
    
    def __init__(self):
        super().__init__(
            source_name="Example News",
            source_url="https://example-news.com",
            scrape_frequency=3600,
            request_delay=2.0,
        )
        self.scrape_url = "https://example-news.com/ai-news"
    
    def extract_articles(self, soup: BeautifulSoup) -> List[Dict[str, Union[str, int]]]:
        """Extract articles from Example News."""
        articles = []
        
        try:
            # Find article containers
            article_elements = soup.select('article.news-item')
            
            for element in article_elements:
                try:
                    # Extract title
                    title_elem = element.select_one('h2.title')
                    if not title_elem:
                        continue
                    title = title_elem.get_text(strip=True)
                    
                    # Extract URL
                    link_elem = element.select_one('a')
                    if not link_elem:
                        continue
                    url = link_elem.get('href', '')
                    url = urljoin(self.source_url, url)
                    
                    # Extract date
                    date_elem = element.select_one('time.published')
                    published_date = None
                    if date_elem:
                        published_date = date_elem.get('datetime')
                    
                    # Extract summary
                    summary_elem = element.select_one('.excerpt')
                    summary = summary_elem.get_text(strip=True) if summary_elem else None
                    
                    article = {
                        'title': title,
                        'url': url,
                    }
                    
                    if published_date:
                        article['published_date'] = published_date
                    
                    if summary:
                        article['summary'] = summary[:500]
                    
                    articles.append(article)
                    
                except Exception as e:
                    logger.warning(f"Error extracting article: {e}")
                    continue
            
            logger.info(f"Extracted {len(articles)} articles from {self.source_name}")
            return articles
            
        except Exception as e:
            logger.error(f"Error extracting articles: {e}", exc_info=True)
            return []
```

## Next Steps

After adding your scraper:

1. ✅ Test it thoroughly
2. ✅ Add unit tests
3. ✅ Update documentation if needed
4. ✅ Submit a pull request

---

For more information:
- [Architecture Overview](ARCHITECTURE.md)
- [API Reference](API.md)

