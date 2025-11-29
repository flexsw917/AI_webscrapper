"""
News source configurations for AI News WebCrawler

Sources are organized by tier based on priority and reliability:
- Tier 1: Premium, high-quality news sources
- Tier 2: Reliable mainstream news sources
- Tier 3: Specialized tech/AI news sources and aggregators
"""

# Tier 1: Premium High-Quality Sources
TIER_1_SOURCES = [
    {
        "name": "The Verge",
        "base_url": "https://www.theverge.com",
        "rss_feeds": [
            "https://www.theverge.com/rss/index.xml",
            "https://www.theverge.com/ai-artificial-intelligence/rss/index.xml",
        ],
        "type": "rss",
        "priority": 1,
        "rate_limit": 2.0,
    },
    {
        "name": "TechCrunch",
        "base_url": "https://techcrunch.com",
        "rss_feeds": [
            "https://techcrunch.com/feed/",
            "https://techcrunch.com/tag/artificial-intelligence/feed/",
        ],
        "type": "rss",
        "priority": 1,
        "rate_limit": 2.0,
    },
    {
        "name": "Ars Technica",
        "base_url": "https://arstechnica.com",
        "rss_feeds": [
            "https://feeds.arstechnica.com/arstechnica/index",
            "https://feeds.arstechnica.com/arstechnica/technology-lab",
        ],
        "type": "rss",
        "priority": 1,
        "rate_limit": 2.0,
    },
]

# Tier 2: Reliable Mainstream Sources
TIER_2_SOURCES = [
    {
        "name": "Wired",
        "base_url": "https://www.wired.com",
        "rss_feeds": [
            "https://www.wired.com/feed/rss",
            "https://www.wired.com/tag/artificial-intelligence/feed/",
        ],
        "type": "rss",
        "priority": 2,
        "rate_limit": 1.5,
    },
    {
        "name": "MIT Technology Review",
        "base_url": "https://www.technologyreview.com",
        "rss_feeds": [
            "https://www.technologyreview.com/feed/",
        ],
        "type": "rss",
        "priority": 2,
        "rate_limit": 1.5,
    },
    {
        "name": "The Guardian - Technology",
        "base_url": "https://www.theguardian.com",
        "rss_feeds": [
            "https://www.theguardian.com/technology/rss",
        ],
        "type": "rss",
        "priority": 2,
        "rate_limit": 1.5,
    },
    {
        "name": "Reuters - Technology",
        "base_url": "https://www.reuters.com",
        "rss_feeds": [
            "https://www.reutersagency.com/feed/?best-topics=tech&post_type=best",
        ],
        "type": "rss",
        "priority": 2,
        "rate_limit": 1.5,
    },
    {
        "name": "BBC Technology",
        "base_url": "https://www.bbc.com",
        "rss_feeds": [
            "https://feeds.bbci.co.uk/news/technology/rss.xml",
        ],
        "type": "rss",
        "priority": 2,
        "rate_limit": 1.5,
    },
]

# Tier 3: Specialized Tech/AI Sources and Aggregators
TIER_3_SOURCES = [
    {
        "name": "Hacker News",
        "base_url": "https://news.ycombinator.com",
        "api_endpoint": "https://hacker-news.firebaseio.com/v0",
        "type": "api",
        "priority": 3,
        "rate_limit": 1.0,
    },
    {
        "name": "Reddit - r/MachineLearning",
        "base_url": "https://www.reddit.com",
        "subreddit": "MachineLearning",
        "type": "reddit",
        "priority": 3,
        "rate_limit": 1.0,
    },
    {
        "name": "Reddit - r/artificial",
        "base_url": "https://www.reddit.com",
        "subreddit": "artificial",
        "type": "reddit",
        "priority": 3,
        "rate_limit": 1.0,
    },
    {
        "name": "Reddit - r/singularity",
        "base_url": "https://www.reddit.com",
        "subreddit": "singularity",
        "type": "reddit",
        "priority": 3,
        "rate_limit": 1.0,
    },
    {
        "name": "IEEE Spectrum",
        "base_url": "https://spectrum.ieee.org",
        "rss_feeds": [
            "https://spectrum.ieee.org/rss",
        ],
        "type": "rss",
        "priority": 3,
        "rate_limit": 1.0,
    },
    {
        "name": "VentureBeat AI",
        "base_url": "https://venturebeat.com",
        "rss_feeds": [
            "https://venturebeat.com/ai/feed/",
        ],
        "type": "rss",
        "priority": 3,
        "rate_limit": 1.0,
    },
    {
        "name": "ZDNet AI",
        "base_url": "https://www.zdnet.com",
        "rss_feeds": [
            "https://www.zdnet.com/topic/artificial-intelligence/rss.xml",
        ],
        "type": "rss",
        "priority": 3,
        "rate_limit": 1.0,
    },
]

# Combined list of all sources
ALL_SOURCES = TIER_1_SOURCES + TIER_2_SOURCES + TIER_3_SOURCES

# Source lookup dictionary by name
SOURCES_BY_NAME = {source["name"]: source for source in ALL_SOURCES}

# Sources by type
RSS_SOURCES = [s for s in ALL_SOURCES if s["type"] == "rss"]
REDDIT_SOURCES = [s for s in ALL_SOURCES if s["type"] == "reddit"]
API_SOURCES = [s for s in ALL_SOURCES if s["type"] == "api"]

# Sources by priority
SOURCES_BY_PRIORITY = {
    1: TIER_1_SOURCES,
    2: TIER_2_SOURCES,
    3: TIER_3_SOURCES,
}

