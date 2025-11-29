# Architecture Overview

This document provides a comprehensive overview of the AI News WebCrawler system architecture, design decisions, and data flow.

## Table of Contents

- [System Overview](#system-overview)
- [Component Architecture](#component-architecture)
- [Data Flow](#data-flow)
- [Scraping Workflow](#scraping-workflow)
- [Scoring Algorithm](#scoring-algorithm)
- [Database Schema](#database-schema)
- [Scheduling System](#scheduling-system)

## System Overview

The AI News WebCrawler is a modular Python application designed to aggregate, process, and score AI-related news articles from multiple sources. The system follows a layered architecture with clear separation of concerns.

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      CLI Interface                           │
│                    (src/main.py)                            │
└──────────────────────┬──────────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
        ▼              ▼              ▼
┌──────────────┐ ┌──────────────┐ ┌──────────────┐
│   Scrapers   │ │  Scheduler   │ │   Reporter   │
│   Module     │ │   Module     │ │   Module     │
└──────┬───────┘ └──────┬───────┘ └──────┬───────┘
       │                 │                 │
       └────────┬────────┴────────┬────────┘
                │                 │
                ▼                 ▼
       ┌─────────────────┐ ┌──────────────┐
       │  Storage Module  │ │ Filter Module│
       │  (Database)      │ │  (Scoring)   │
       └─────────────────┘ └──────────────┘
                │
                ▼
       ┌─────────────────┐
       │  SQLite Database │
       └─────────────────┘
```

## Component Architecture

### 1. Configuration Layer

**Location**: `src/config/`

#### `sources.py`
- Defines all news sources organized by tier
- Each source includes:
  - Name, base URL, RSS feeds
  - Source type (RSS, Reddit, API)
  - Priority tier (1-3)
  - Rate limiting settings

#### `keywords.py`
- High-value keywords (60+ AI/ML terms)
- Medium-value keywords (40+ tech terms)
- Used for content filtering and scoring

### 2. Scraping Layer

**Location**: `src/scrapers/`

#### Base Scraper (`base_scraper.py`)
Abstract base class providing:
- HTTP request handling with retry logic
- Rate limiting and robots.txt compliance
- User-Agent rotation
- HTML parsing with BeautifulSoup
- Error handling and logging

**Key Methods**:
- `get_page(url)`: Fetch web page with retry logic
- `parse_html(html)`: Parse HTML content
- `extract_articles(soup)`: Abstract method (implemented by subclasses)
- `check_robots_txt(url)`: Verify robots.txt compliance

#### Specific Scrapers
Each source has its own scraper class inheriting from `BaseScraper`:
- `TechCrunchScraper`
- `VentureBeatScraper`
- `VergeScraper`
- `AINewsScraper`
- `HackerNewsScraper`

Each implements `extract_articles()` with site-specific logic.

### 3. Utility Layer

**Location**: `src/utils/`

#### Storage (`storage.py`)
Database operations:
- `init_database()`: Create database schema
- `insert_article()`: Insert article with duplicate checking
- `check_duplicate()`: Check for existing articles
- `get_articles_by_date()`: Retrieve articles by date
- `get_high_priority_articles()`: Get high-scoring articles

#### Filters (`filters.py`)
Scoring and filtering:
- `calculate_video_score()`: Main scoring function
- `calculate_keyword_score()`: Keyword matching (0-3.0)
- `calculate_source_authority_score()`: Source tier (0-2.0)
- `calculate_engagement_score()`: Upvotes/comments (0-2.0)
- `calculate_recency_score()`: Publication date (0-1.5)
- `calculate_title_quality_score()`: Title analysis (0-1.5)

#### Deduplicator (`deduplicator.py`)
Duplicate detection:
- `normalize_url()`: URL normalization
- `calculate_similarity()`: Title similarity using difflib
- `is_duplicate()`: Duplicate detection

#### Scheduler (`scheduler.py`)
Automated scheduling:
- `ScraperScheduler` class
- Tier-based scheduling
- Thread-safe execution
- Error handling and logging

#### Reporter (`reporter.py`)
Report generation:
- `generate_daily_report()`: Create daily summary
- `create_html_report()`: Generate HTML report
- `get_scraping_stats()`: Parse log statistics

## Data Flow

### Scraping Flow

```
┌─────────────┐
│   Source    │
│   Website   │
└──────┬──────┘
       │
       │ HTTP Request
       ▼
┌─────────────┐
│   Scraper   │
│   (get_page)│
└──────┬──────┘
       │
       │ HTML Content
       ▼
┌─────────────┐
│   Parser    │
│ (parse_html)│
└──────┬──────┘
       │
       │ BeautifulSoup
       ▼
┌─────────────┐
│  Extractor  │
│(extract_    │
│ articles)   │
└──────┬──────┘
       │
       │ Article Dicts
       ▼
┌─────────────┐
│   Filter    │
│  (calculate │
│   score)    │
└──────┬──────┘
       │
       │ Scored Articles
       ▼
┌─────────────┐
│  Dedupe     │
│  Check      │
└──────┬──────┘
       │
       │ New Articles
       ▼
┌─────────────┐
│  Database   │
│  (Storage)  │
└─────────────┘
```

### Scoring Flow

```
Article Dictionary
       │
       ├─────────────────────────────────────┐
       │                                     │
       ▼                                     ▼
┌──────────────┐                    ┌──────────────┐
│   Keyword    │                    │   Source     │
│   Matching   │                    │   Authority  │
│   (0-3.0)    │                    │   (0-2.0)    │
└──────┬───────┘                    └──────┬───────┘
       │                                     │
       ├─────────────────────────────────────┤
       │                                     │
       ▼                                     ▼
┌──────────────┐                    ┌──────────────┐
│ Engagement   │                    │   Recency    │
│  (0-2.0)     │                    │   (0-1.5)    │
└──────┬───────┘                    └──────┬───────┘
       │                                     │
       ├─────────────────────────────────────┤
       │                                     │
       ▼                                     ▼
┌──────────────┐                    ┌──────────────┐
│ Title Quality│                    │   Combined   │
│   (0-1.5)    │                    │   Score      │
└──────┬───────┘                    │   (0-10.0)   │
       │                            └──────────────┘
       │
       └──────────────┬──────────────┘
                      │
                      ▼
              Final Video Score
```

## Scraping Workflow

### Step-by-Step Process

1. **Initialization**
   - Load configuration from `config.py` and `.env`
   - Initialize database if needed
   - Set up logging

2. **Source Selection**
   - User specifies tier or specific source
   - System loads source configuration

3. **Scraper Instantiation**
   - Create scraper instance for source
   - Initialize robots.txt parser
   - Set up rate limiting

4. **Page Fetching**
   - Check robots.txt compliance
   - Apply rate limiting
   - Fetch page with retry logic
   - Handle errors gracefully

5. **HTML Parsing**
   - Parse HTML with BeautifulSoup
   - Extract article elements
   - Build article dictionaries

6. **Article Processing**
   - Add metadata (source, date_scraped)
   - Calculate video score
   - Check for duplicates

7. **Database Storage**
   - Insert new articles
   - Skip duplicates
   - Log results

8. **Report Generation** (if scheduled)
   - Aggregate daily statistics
   - Generate HTML and JSON reports
   - Save to output directory

## Scoring Algorithm

The scoring algorithm evaluates articles on a 0-10 scale based on five factors:

### 1. Keyword Match (0-3.0 points)

Searches article title and summary for high-value keywords:
- **1-2 keywords**: 1.5 points
- **3-4 keywords**: 2.5 points
- **5+ keywords**: 3.0 points

**Keywords include**: OpenAI, GPT, ChatGPT, Claude, machine learning, deep learning, AGI, etc.

### 2. Source Authority (0-2.0 points)

Based on source tier:
- **Tier 1**: 2.0 points (Premium sources)
- **Tier 2**: 1.5 points (Mainstream sources)
- **Tier 3**: 2.0 points (Specialized sources)
- **Tier 4**: 1.0 points (Unknown sources)

### 3. Engagement (0-2.0 points)

Normalizes upvotes and comments using logarithmic scaling:
- Formula: `log(upvotes + 1) / log(10001) * 0.6 + log(comments + 1) / log(1001) * 0.4`
- Upvotes weighted 60%, comments 40%
- Scaled to 0-2.0 range

### 4. Recency (0-1.5 points)

Based on publication date:
- **Within 24 hours**: 1.5 points
- **Within 48 hours**: 0.75 points
- **Older**: 0 points

### 5. Title Quality (0-1.5 points)

Checks for:
- **Numbers** (0.5 points): Indicates lists or metrics
- **Action words** (0.5 points): launches, announces, releases, etc.
- **Controversy terms** (0.5 points): warns, bans, lawsuit, etc.

### Final Score Calculation

```python
total_score = (
    keyword_score +      # 0-3.0
    source_score +       # 0-2.0
    engagement_score +   # 0-2.0
    recency_score +      # 0-1.5
    title_score          # 0-1.5
)
# Total: 0-10.0
```

**High Priority Threshold**: Articles with score ≥ 7.5 are considered high-priority.

## Database Schema

### Articles Table

```sql
CREATE TABLE articles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    url TEXT UNIQUE NOT NULL,
    source TEXT,
    date_published TEXT,
    date_scraped TEXT NOT NULL,
    summary TEXT,
    engagement_json TEXT,      -- JSON string
    score REAL,
    keywords_json TEXT,         -- JSON string
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes
CREATE INDEX idx_url ON articles(url);
CREATE INDEX idx_date_scraped ON articles(date_scraped);
CREATE INDEX idx_score ON articles(score);
```

### Field Descriptions

- **id**: Auto-incrementing primary key
- **title**: Article title (required)
- **url**: Article URL (required, unique)
- **source**: Source name (e.g., "TechCrunch")
- **date_published**: Publication date (ISO format)
- **date_scraped**: Scraping timestamp (ISO format, required)
- **summary**: Article summary or excerpt
- **engagement_json**: JSON string with upvotes/comments
- **score**: Video potential score (0-10.0)
- **keywords_json**: JSON array of matched keywords
- **created_at**: Database insertion timestamp

## Scheduling System

### Scheduler Architecture

```
┌─────────────────────────────────────┐
│      ScraperScheduler               │
│                                     │
│  ┌──────────────────────────────┐  │
│  │   Schedule Jobs              │  │
│  │   - Tier 1: 4x daily        │  │
│  │   - Tier 2: 2x daily         │  │
│  │   - Tier 3: 2x daily         │  │
│  │   - Report: 1x daily         │  │
│  └──────────────┬───────────────┘  │
│                  │                  │
│                  ▼                  │
│  ┌──────────────────────────────┐  │
│  │   Scheduler Thread           │  │
│  │   (runs every 60 seconds)    │  │
│  └──────────────┬───────────────┘  │
│                  │                  │
│                  ▼                  │
│  ┌──────────────────────────────┐  │
│  │   Job Execution              │  │
│  │   - Prevents overlapping      │  │
│  │   - Error handling            │  │
│  │   - Logging                   │  │
│  └──────────────────────────────┘  │
└─────────────────────────────────────┘
```

### Schedule Configuration

| Tier | Frequency | Times (UTC) |
|------|-----------|------------|
| Tier 1 | Every 6 hours | 0:00, 6:00, 12:00, 18:00 |
| Tier 2 | Every 12 hours | 8:00, 20:00 |
| Tier 3 | Twice daily | 9:00, 17:00 |
| Daily Report | Once daily | 22:00 |

### Thread Safety

The scheduler uses:
- **Threading locks** to prevent overlapping scrapes
- **Active scrape tracking** to monitor running jobs
- **Graceful shutdown** with timeout for active scrapes

## Error Handling

### Retry Logic

HTTP requests use exponential backoff:
- **Max retries**: 3 attempts
- **Backoff**: `2^retry_count + random(0,1)` seconds
- **User-Agent rotation** on retry

### Error Types Handled

1. **Network Errors**: Connection timeouts, DNS failures
2. **HTTP Errors**: 4xx, 5xx status codes
3. **Parsing Errors**: Invalid HTML, missing elements
4. **Database Errors**: Locked database, constraint violations
5. **Rate Limiting**: 429 Too Many Requests

### Logging

All errors are logged with:
- Error type and message
- Stack trace (if available)
- Source and URL context
- Timestamp

Logs are written to:
- Console (INFO level)
- File: `logs/crawler.log` (configurable level)

## Performance Considerations

### Rate Limiting

- **Default delay**: 1.0-3.0 seconds between requests
- **Configurable**: Via `REQUEST_DELAY` in `.env`
- **Per-source**: Each source can have custom rate limits

### Database Optimization

- **Indexes**: On URL, date_scraped, and score
- **Batch operations**: Where possible
- **Connection pooling**: Single connection per operation

### Memory Management

- **Streaming**: Large HTML parsed incrementally
- **Garbage collection**: Explicit cleanup after scraping
- **Article batching**: Process in chunks for large sources

## Security Considerations

### Robots.txt Compliance

- Checks robots.txt before scraping
- Respects crawl-delay directives
- Honors disallow rules

### User-Agent Rotation

- Rotates between 5 different user agents
- Prevents detection patterns
- Configurable via `USER_AGENT` in `.env`

### API Credentials

- Stored in `.env` file (not in code)
- `.env` excluded from version control
- Reddit credentials encrypted in transit

## Future Enhancements

Potential improvements:
- **Caching**: Cache parsed HTML to reduce requests
- **Distributed scraping**: Multi-process/multi-machine support
- **Real-time updates**: WebSocket notifications for new articles
- **ML-based scoring**: Train model on article engagement data
- **API endpoint**: REST API for accessing scraped articles
- **Dashboard**: Web interface for monitoring and configuration

---

For more information, see:
- [Adding Sources Guide](ADDING_SOURCES.md)
- [API Reference](API.md)

