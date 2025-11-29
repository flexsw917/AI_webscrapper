# API Reference

Complete function and class reference for the AI News WebCrawler.

## Table of Contents

- [Scrapers](#scrapers)
- [Storage Module](#storage-module)
- [Filters Module](#filters-module)
- [Deduplicator Module](#deduplicator-module)
- [Scheduler Module](#scheduler-module)
- [Reporter Module](#reporter-module)
- [Configuration](#configuration)

## Scrapers

### BaseScraper

Base class for all scrapers. Located in `src/scrapers/base_scraper.py`.

#### `BaseScraper.__init__(source_name, source_url, scrape_frequency, request_delay=None, request_timeout=10, max_retries=3, respect_robots=True)`

Initialize the base scraper.

**Parameters**:
- `source_name` (str): Name of the news source
- `source_url` (str): Base URL of the news source
- `scrape_frequency` (int): How often to scrape in seconds
- `request_delay` (float, optional): Delay between requests. If None, uses random 2-3s delay
- `request_timeout` (int): Timeout for HTTP requests in seconds (default: 10)
- `max_retries` (int): Maximum number of retry attempts (default: 3)
- `respect_robots` (bool): Whether to check robots.txt (default: True)

**Raises**:
- `ValueError`: If source_name or source_url is empty

**Example**:
```python
scraper = BaseScraper(
    source_name="Example News",
    source_url="https://example.com",
    scrape_frequency=3600
)
```

#### `BaseScraper.get_page(url, retry_count=0, **kwargs) -> Optional[str]`

Fetch a web page with error handling, rate limiting, and retry logic.

**Parameters**:
- `url` (str): URL to fetch
- `retry_count` (int): Internal counter for retry attempts
- `**kwargs`: Additional arguments to pass to requests.get()

**Returns**:
- `Optional[str]`: HTML content of the page, or None if all retries failed

**Example**:
```python
html = scraper.get_page("https://example.com/news")
if html:
    soup = scraper.parse_html(html)
```

#### `BaseScraper.parse_html(html_content, parser="html.parser") -> Optional[BeautifulSoup]`

Parse HTML content using BeautifulSoup.

**Parameters**:
- `html_content` (str): HTML content string to parse
- `parser` (str): Parser to use (default: "html.parser", can use "lxml" if available)

**Returns**:
- `Optional[BeautifulSoup]`: Parsed BeautifulSoup object, or None if parsing fails

**Example**:
```python
soup = scraper.parse_html(html_content)
if soup:
    title = soup.find('title')
```

#### `BaseScraper.check_robots_txt(url=None) -> bool`

Verify if scraping the given URL is allowed by robots.txt.

**Parameters**:
- `url` (str, optional): URL to check. If None, checks the base source_url

**Returns**:
- `bool`: True if scraping is allowed, False otherwise. Returns True if robots.txt is not being respected or unavailable.

**Example**:
```python
if scraper.check_robots_txt("https://example.com/article"):
    html = scraper.get_page("https://example.com/article")
```

#### `BaseScraper.extract_articles(soup) -> List[Dict[str, Union[str, int]]]`

Extract articles from parsed HTML. **Abstract method** - must be implemented by subclasses.

**Parameters**:
- `soup` (BeautifulSoup): BeautifulSoup object containing parsed HTML

**Returns**:
- `List[Dict[str, Union[str, int]]]`: List of article dictionaries. Each article should contain at minimum:
  - `title` (str): Article title
  - `url` (str): Article URL
  - `published_date` (str, optional): Publication date (ISO format or timestamp)
  - `content` (str, optional): Article content/summary

**Raises**:
- `NotImplementedError`: Must be implemented by subclasses

#### `BaseScraper.save_to_json(articles, output_dir, filename=None) -> Optional[Path]`

Save scraped articles to a JSON file.

**Parameters**:
- `articles` (List[Dict]): List of article dictionaries to save
- `output_dir` (Union[str, Path]): Directory to save the JSON file
- `filename` (str, optional): Optional filename. If None, uses timestamp-based name

**Returns**:
- `Optional[Path]`: Path to the saved JSON file, or None if save failed

**Example**:
```python
articles = scraper.extract_articles(soup)
output_path = scraper.save_to_json(articles, "output/")
```

## Storage Module

Located in `src/utils/storage.py`. Provides database operations.

### `init_database(db_path) -> None`

Create SQLite database with articles table if it doesn't exist.

**Parameters**:
- `db_path` (Union[str, Path]): Path to the SQLite database file

**Raises**:
- `sqlite3.Error`: If database creation fails

**Example**:
```python
from src.utils.storage import init_database
init_database("data/news_crawler.db")
```

### `insert_article(db_path, article_dict) -> bool`

Insert article into database.

**Parameters**:
- `db_path` (Union[str, Path]): Path to the SQLite database file
- `article_dict` (Dict[str, Any]): Dictionary containing article data with keys:
  - `title` (required): Article title
  - `url` (required): Article URL
  - `source` (optional): Source name
  - `date_published` (optional): Publication date
  - `date_scraped` (optional): Scraping timestamp (defaults to current timestamp)
  - `summary` (optional): Article summary
  - `engagement_json` (optional): Dict or JSON string with engagement data
  - `score` (optional): Video potential score
  - `keywords_json` (optional): Dict or JSON string with matched keywords

**Returns**:
- `bool`: True if article was inserted (new), False if it was a duplicate

**Raises**:
- `sqlite3.Error`: If database operation fails
- `ValueError`: If required fields are missing

**Example**:
```python
from src.utils.storage import insert_article

article = {
    'title': 'AI Breakthrough',
    'url': 'https://example.com/article',
    'source': 'TechCrunch',
    'score': 8.5
}

if insert_article("data/news_crawler.db", article):
    print("Article inserted successfully")
```

### `check_duplicate(db_path, url, title, similarity_threshold=0.9) -> bool`

Check if article exists by URL or title similarity.

**Parameters**:
- `db_path` (Union[str, Path]): Path to the SQLite database file
- `url` (str): Article URL to check
- `title` (str): Article title to check
- `similarity_threshold` (float): Minimum similarity score to consider duplicate (default: 0.9)

**Returns**:
- `bool`: True if duplicate found, False otherwise

**Raises**:
- `sqlite3.Error`: If database query fails

**Example**:
```python
from src.utils.storage import check_duplicate

if check_duplicate("data/news_crawler.db", url, title):
    print("Duplicate article found")
```

### `get_articles_by_date(db_path, date) -> List[Dict[str, Any]]`

Retrieve all articles from specific date.

**Parameters**:
- `db_path` (Union[str, Path]): Path to the SQLite database file
- `date` (Union[str, datetime]): Date to filter by. Can be:
  - datetime object
  - ISO format string (YYYY-MM-DD)
  - Date string in YYYY-MM-DD format

**Returns**:
- `List[Dict[str, Any]]`: List of article dictionaries

**Raises**:
- `sqlite3.Error`: If database query fails
- `ValueError`: If date format is invalid

**Example**:
```python
from src.utils.storage import get_articles_by_date
from datetime import date

articles = get_articles_by_date("data/news_crawler.db", date(2024, 11, 28))
print(f"Found {len(articles)} articles")
```

### `get_high_priority_articles(db_path, min_score=7.5, days=1) -> List[Dict[str, Any]]`

Get high-scoring recent articles.

**Parameters**:
- `db_path` (Union[str, Path]): Path to the SQLite database file
- `min_score` (float): Minimum score threshold (default: 7.5)
- `days` (int): Number of days to look back (default: 1)

**Returns**:
- `List[Dict[str, Any]]`: List of article dictionaries sorted by score (descending)

**Raises**:
- `sqlite3.Error`: If database query fails

**Example**:
```python
from src.utils.storage import get_high_priority_articles

high_priority = get_high_priority_articles("data/news_crawler.db", min_score=8.0, days=7)
for article in high_priority:
    print(f"{article['title']}: {article['score']}")
```

## Filters Module

Located in `src/utils/filters.py`. Provides scoring and filtering functions.

### `calculate_video_score(article_dict) -> float`

Calculate overall video potential score (0-10.0).

**Parameters**:
- `article_dict` (Dict[str, Any]): Article dictionary with fields:
  - `title` (required): Article title
  - `url` (required): Article URL
  - `source` (optional): Source name
  - `date_published` (optional): Publication date
  - `summary` (optional): Article summary
  - `engagement` (optional): Dict with 'upvotes' and 'comments'

**Returns**:
- `float`: Score from 0.0 to 10.0

**Example**:
```python
from src.utils.filters import calculate_video_score

article = {
    'title': 'OpenAI launches GPT-5',
    'source': 'TechCrunch',
    'date_published': '2024-11-28T10:00:00',
    'engagement': {'upvotes': 5000, 'comments': 200}
}

score = calculate_video_score(article)
print(f"Video score: {score:.2f}")
```

### `calculate_keyword_score(article_dict) -> float`

Calculate keyword match score (0-3.0 points).

**Parameters**:
- `article_dict` (Dict[str, Any]): Article dictionary

**Returns**:
- `float`: Score from 0.0 to 3.0

**Scoring**:
- 1-2 keywords: 1.5 points
- 3-4 keywords: 2.5 points
- 5+ keywords: 3.0 points

### `calculate_source_authority_score(article_dict) -> float`

Calculate source authority score (0-2.0 points).

**Parameters**:
- `article_dict` (Dict[str, Any]): Article dictionary

**Returns**:
- `float`: Score from 0.0 to 2.0

**Scoring**:
- Tier 1: 2.0 points
- Tier 2: 1.5 points
- Tier 3: 2.0 points
- Tier 4: 1.0 points

### `calculate_engagement_score(article_dict) -> float`

Calculate engagement score (0-2.0 points).

**Parameters**:
- `article_dict` (Dict[str, Any]): Article dictionary with 'engagement' key

**Returns**:
- `float`: Score from 0.0 to 2.0

**Scoring**: Normalizes upvotes and comments using logarithmic scaling.

### `calculate_recency_score(article_dict) -> float`

Calculate recency score (0-1.5 points).

**Parameters**:
- `article_dict` (Dict[str, Any]): Article dictionary with 'date_published' key

**Returns**:
- `float`: Score from 0.0 to 1.5

**Scoring**:
- Published within 24 hours: 1.5 points
- Published within 48 hours: 0.75 points
- Older: 0 points

### `calculate_title_quality_score(article_dict) -> float`

Calculate title quality score (0-1.5 points).

**Parameters**:
- `article_dict` (Dict[str, Any]): Article dictionary

**Returns**:
- `float`: Score from 0.0 to 1.5

**Scoring**:
- Numbers: 0.5 points
- Action words: 0.5 points
- Controversy terms: 0.5 points

### `is_high_priority(article_dict) -> bool`

Check if article is high priority (score >= 7.5).

**Parameters**:
- `article_dict` (Dict[str, Any]): Article dictionary

**Returns**:
- `bool`: True if article score >= 7.5, False otherwise

**Example**:
```python
from src.utils.filters import is_high_priority

if is_high_priority(article):
    print("High priority article!")
```

### `filter_by_keywords(articles, required_keywords=None) -> List[Dict[str, Any]]`

Filter articles by required keywords.

**Parameters**:
- `articles` (List[Dict[str, Any]]): List of article dictionaries
- `required_keywords` (Optional[List[str]]): Optional list of keywords to filter by. If None, uses HIGH_VALUE_KEYWORDS

**Returns**:
- `List[Dict[str, Any]]`: Filtered list of articles containing at least one required keyword

**Example**:
```python
from src.utils.filters import filter_by_keywords

filtered = filter_by_keywords(articles, required_keywords=['OpenAI', 'GPT'])
print(f"Filtered to {len(filtered)} articles")
```

### `rank_articles(articles) -> List[Dict[str, Any]]`

Rank articles by video_score in descending order.

**Parameters**:
- `articles` (List[Dict[str, Any]]): List of article dictionaries

**Returns**:
- `List[Dict[str, Any]]`: Sorted list of articles (highest score first)

**Example**:
```python
from src.utils.filters import rank_articles

ranked = rank_articles(articles)
for article in ranked[:10]:  # Top 10
    print(f"{article['title']}: {article.get('video_score', 0):.2f}")
```

## Deduplicator Module

Located in `src/utils/deduplicator.py`. Provides duplicate detection.

### `normalize_url(url) -> str`

Normalize URL for consistent comparison.

**Parameters**:
- `url` (str): URL string to normalize

**Returns**:
- `str`: Normalized URL string

**Normalization**:
- Converts to lowercase
- Removes fragments (#)
- Removes trailing slashes
- Normalizes query parameters (sorted)
- Removes default ports (80, 443)

**Example**:
```python
from src.utils.deduplicator import normalize_url

normalized = normalize_url("https://example.com/article/?b=2&a=1#section")
# Returns: "https://example.com/article/?a=1&b=2"
```

### `calculate_similarity(title1, title2) -> float`

Calculate similarity score between two titles using difflib.

**Parameters**:
- `title1` (str): First title string
- `title2` (str): Second title string

**Returns**:
- `float`: Similarity score between 0.0 and 1.0 (1.0 = identical)

**Example**:
```python
from src.utils.deduplicator import calculate_similarity

similarity = calculate_similarity("AI News Today", "AI News Yesterday")
# Returns: 0.75
```

### `is_duplicate(article, existing_articles, similarity_threshold=0.9) -> bool`

Check if an article is a duplicate of any existing articles.

**Parameters**:
- `article` (Dict[str, Any]): Article dictionary with 'url' and 'title' keys
- `existing_articles` (List[Dict[str, Any]]): List of existing article dictionaries
- `similarity_threshold` (float): Minimum similarity score to consider duplicate (default: 0.9)

**Returns**:
- `bool`: True if duplicate found, False otherwise

**Example**:
```python
from src.utils.deduplicator import is_duplicate

article = {'url': 'https://example.com/news', 'title': 'AI Breakthrough'}
existing = [{'url': 'https://example.com/news', 'title': 'Other News'}]

if is_duplicate(article, existing):
    print("Duplicate found")
```

## Scheduler Module

Located in `src/utils/scheduler.py`. Provides automated scheduling.

### `ScraperScheduler`

Class for managing automated scraping schedules.

#### `ScraperScheduler.__init__(db_path=None, output_dir=None)`

Initialize the scraper scheduler.

**Parameters**:
- `db_path` (Optional[Path]): Path to SQLite database. If None, uses default from config.
- `output_dir` (Optional[Path]): Directory for output files. If None, uses default from config.

**Example**:
```python
from src.utils.scheduler import ScraperScheduler
from config import DATABASE_PATH, OUTPUT_DIR

scheduler = ScraperScheduler(db_path=DATABASE_PATH, output_dir=OUTPUT_DIR)
```

#### `ScraperScheduler.start() -> None`

Begin scheduled execution in a separate thread.

**Example**:
```python
scheduler.start()
# Scheduler runs in background
```

#### `ScraperScheduler.stop() -> None`

Graceful shutdown of the scheduler.

**Example**:
```python
scheduler.stop()
```

#### `ScraperScheduler.run_scraper(tier, sources_list) -> Dict[str, Any]`

Execute scraping for a specific tier.

**Parameters**:
- `tier` (int): Tier number (1, 2, 3, or 4)
- `sources_list` (List[Dict[str, Any]]): List of source dictionaries to scrape

**Returns**:
- `Dict[str, Any]`: Dictionary with scraping results:
  - `tier`: Tier number
  - `total_sources`: Number of sources
  - `successful`: Number of successful scrapes
  - `failed`: Number of failed scrapes
  - `total_articles`: Total articles saved
  - `errors`: List of error messages

**Example**:
```python
from src.config.sources import TIER_1_SOURCES

results = scheduler.run_scraper(1, TIER_1_SOURCES)
print(f"Scraped {results['total_articles']} articles")
```

#### `ScraperScheduler.get_status() -> Dict[str, Any]`

Get current scheduler status.

**Returns**:
- `Dict[str, Any]`: Dictionary with status information:
  - `running`: Whether scheduler is running
  - `active_scrapes`: List of currently active scrapes
  - `scheduled_jobs`: Number of scheduled jobs
  - `next_run_times`: List of next run times for jobs

**Example**:
```python
status = scheduler.get_status()
print(f"Scheduler running: {status['running']}")
```

## Reporter Module

Located in `src/utils/reporter.py`. Provides report generation.

### `generate_daily_report(db_path, report_date=None) -> Optional[Path]`

Create summary report for a specific date.

**Parameters**:
- `db_path` (Path): Path to SQLite database
- `report_date` (Optional[date]): Date to generate report for. If None, uses today's date.

**Returns**:
- `Optional[Path]`: Path to the generated report file (HTML), or None if generation failed

**Report Contents**:
- Total articles scraped
- Articles by source
- Top 10 articles by score
- High-priority articles (score >= 7.5)

**Example**:
```python
from src.utils.reporter import generate_daily_report
from datetime import date
from config import DATABASE_PATH

report_path = generate_daily_report(DATABASE_PATH, date(2024, 11, 28))
if report_path:
    print(f"Report saved to {report_path}")
```

### `create_html_report(report_data, output_path) -> bool`

Generate readable HTML summary report.

**Parameters**:
- `report_data` (Dict[str, Any]): Dictionary containing report data from generate_daily_report()
- `output_path` (Path): Path where HTML file should be saved

**Returns**:
- `bool`: True if successful, False otherwise

### `get_scraping_stats(log_path) -> Dict[str, Any]`

Parse logs for success rate, errors, and timing information.

**Parameters**:
- `log_path` (Path): Path to the log file

**Returns**:
- `Dict[str, Any]`: Dictionary containing:
  - `total_scrapes`: Total number of scrapes
  - `successful_scrapes`: Number of successful scrapes
  - `failed_scrapes`: Number of failed scrapes
  - `success_rate`: Success rate percentage
  - `total_articles`: Total articles scraped
  - `errors`: List of error messages
  - `last_scrape`: Timestamp of last scrape

**Example**:
```python
from src.utils.reporter import get_scraping_stats
from config import LOG_FILE

stats = get_scraping_stats(LOG_FILE)
print(f"Success rate: {stats['success_rate']:.1f}%")
```

## Configuration

### Global Configuration (`config.py`)

Configuration loaded from environment variables:

- `DATABASE_PATH`: Path to SQLite database
- `OUTPUT_DIR`: Directory for output files
- `LOGS_DIR`: Directory for log files
- `LOG_LEVEL`: Logging level (INFO, DEBUG, etc.)
- `REDDIT_CLIENT_ID`: Reddit API client ID
- `REDDIT_CLIENT_SECRET`: Reddit API client secret
- `REDDIT_USER_AGENT`: Reddit API user agent
- `REQUEST_TIMEOUT`: Request timeout in seconds
- `REQUEST_DELAY`: Delay between requests in seconds
- `MAX_RETRIES`: Maximum retry attempts
- `USER_AGENT`: HTTP User-Agent string
- `RATE_LIMIT_ENABLED`: Enable rate limiting
- `RATE_LIMIT_REQUESTS_PER_MINUTE`: Rate limit threshold

### Source Configuration (`src/config/sources.py`)

- `ALL_SOURCES`: List of all configured sources
- `TIER_1_SOURCES`: Tier 1 sources (premium)
- `TIER_2_SOURCES`: Tier 2 sources (mainstream)
- `TIER_3_SOURCES`: Tier 3 sources (specialized)
- `SOURCES_BY_NAME`: Dictionary mapping source names to configurations
- `SOURCES_BY_PRIORITY`: Dictionary mapping tier numbers to source lists

### Keyword Configuration (`src/config/keywords.py`)

- `HIGH_VALUE_KEYWORDS`: List of high-value AI/ML keywords (60+)
- `MEDIUM_VALUE_KEYWORDS`: List of medium-value tech keywords (40+)

---

For more information:
- [Architecture Overview](ARCHITECTURE.md)
- [Adding Sources Guide](ADDING_SOURCES.md)

