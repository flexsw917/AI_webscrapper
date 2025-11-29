"""
Web scrapers module for AI News WebCrawler
"""

from src.scrapers.base_scraper import BaseScraper
from src.scrapers.techcrunch_scraper import TechCrunchScraper
from src.scrapers.venturebeat_scraper import VentureBeatScraper
from src.scrapers.verge_scraper import VergeScraper
from src.scrapers.ai_news_scraper import AINewsScraper
from src.scrapers.hackernews_scraper import HackerNewsScraper
from src.scrapers.openai_scraper import OpenAIBlogScraper
from src.scrapers.google_ai_scraper import GoogleAIBlogScraper
from src.scrapers.anthropic_scraper import AnthropicNewsScraper

__all__ = [
    "BaseScraper",
    "TechCrunchScraper",
    "VentureBeatScraper",
    "VergeScraper",
    "AINewsScraper",
    "HackerNewsScraper",
    "OpenAIBlogScraper",
    "GoogleAIBlogScraper",
    "AnthropicNewsScraper",
]
