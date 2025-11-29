"""
Intelligence layer for scoring article video potential and filtering.

This module provides scoring and filtering functions to evaluate articles
based on their potential for video content creation.
"""

import re
import logging
import math
from datetime import datetime
from typing import Dict, List, Any, Optional, Union

from src.config.keywords import HIGH_VALUE_KEYWORDS
from src.config.sources import (
    TIER_1_SOURCES,
    TIER_2_SOURCES,
    TIER_3_SOURCES
)

# Initialize logger
logger = logging.getLogger(__name__)

# Constants for scoring and filtering

# Action words that indicate newsworthy events
ACTION_WORDS = [
    'launches', 'announces', 'releases', 'unveils', 'breakthrough',
    'introduces', 'debuts', 'reveals', 'unveils', 'rolls out',
    'debuts', 'premieres', 'starts', 'begins', 'commences',
    'unveils', 'discloses', 'exposes', 'shows', 'demonstrates',
    'achieves', 'completes', 'finishes', 'succeeds', 'wins',
    'acquires', 'merges', 'partners', 'collaborates', 'teams up',
    'upgrades', 'enhances', 'improves', 'optimizes', 'refines'
]

# Controversy words that indicate engaging content
CONTROVERSY_WORDS = [
    'threatens', 'warns', 'bans', 'lawsuit', 'controversy',
    'scandal', 'crisis', 'danger', 'risk', 'threat',
    'attack', 'breach', 'hack', 'leak', 'exposed',
    'criticizes', 'condemns', 'opposes', 'protests', 'rejects',
    'fails', 'crashes', 'outage', 'down', 'broken',
    'lawsuit', 'sued', 'legal', 'court', 'trial',
    'banned', 'blocked', 'restricted', 'limited', 'prohibited',
    'concern', 'worries', 'fears', 'alarm', 'alert'
]

# Major company names that add authority and interest
COMPANY_NAMES = [
    'OpenAI', 'Anthropic', 'Google', 'Meta', 'Microsoft',
    'Apple', 'Amazon', 'Tesla', 'NVIDIA', 'Intel',
    'IBM', 'Oracle', 'Salesforce', 'Adobe', 'SAP',
    'Palantir', 'Databricks', 'Snowflake', 'MongoDB',
    'Elastic', 'Splunk', 'ServiceNow', 'Workday', 'Zoom',
    'Netflix', 'Disney', 'Warner', 'Universal', 'Sony',
    'Facebook', 'Twitter', 'X', 'LinkedIn', 'TikTok',
    'ByteDance', 'Alibaba', 'Tencent', 'Baidu', 'Huawei'
]


def extract_keywords(text: str) -> List[str]:
    """
    Extract matched keywords from text using regex (case-insensitive).
    
    Searches for HIGH_VALUE_KEYWORDS in the provided text and returns
    a list of all matched keywords.
    
    Args:
        text: Text to search for keywords (title, summary, etc.)
    
    Returns:
        List of matched keywords (case-insensitive matches)
    
    Example:
        >>> extract_keywords("OpenAI releases new GPT model")
        ['OpenAI', 'GPT']
    """
    if not text:
        return []
    
    text_lower = text.lower()
    matched_keywords = []
    
    for keyword in HIGH_VALUE_KEYWORDS:
        # Use word boundaries to avoid partial matches
        pattern = r'\b' + re.escape(keyword.lower()) + r'\b'
        if re.search(pattern, text_lower, re.IGNORECASE):
            matched_keywords.append(keyword)
    
    logger.debug(f"Extracted {len(matched_keywords)} keywords from text")
    return matched_keywords


def has_action_words(title: str) -> bool:
    """
    Check if title contains action words that indicate newsworthy events.
    
    Args:
        title: Article title to check
    
    Returns:
        True if title contains any action words, False otherwise
    
    Example:
        >>> has_action_words("OpenAI launches new AI model")
        True
        >>> has_action_words("A brief history of AI")
        False
    """
    if not title:
        return False
    
    title_lower = title.lower()
    
    for action_word in ACTION_WORDS:
        pattern = r'\b' + re.escape(action_word.lower()) + r'\b'
        if re.search(pattern, title_lower, re.IGNORECASE):
            logger.debug(f"Found action word '{action_word}' in title")
            return True
    
    return False


def has_controversy_words(title: str) -> bool:
    """
    Check if title contains controversy words that indicate engaging content.
    
    Args:
        title: Article title to check
    
    Returns:
        True if title contains any controversy words, False otherwise
    """
    if not title:
        return False
    
    title_lower = title.lower()
    
    for controversy_word in CONTROVERSY_WORDS:
        pattern = r'\b' + re.escape(controversy_word.lower()) + r'\b'
        if re.search(pattern, title_lower, re.IGNORECASE):
            logger.debug(f"Found controversy word '{controversy_word}' in title")
            return True
    
    return False


def has_numbers(title: str) -> bool:
    """
    Check if title contains numbers (indicating specific metrics or lists).
    
    Args:
        title: Article title to check
    
    Returns:
        True if title contains numbers, False otherwise
    
    Example:
        >>> has_numbers("Top 10 AI breakthroughs")
        True
        >>> has_numbers("AI breakthrough announced")
        False
    """
    if not title:
        return False
    
    # Check for digits or written numbers (one, two, three, etc.)
    has_digits = bool(re.search(r'\d+', title))
    
    # Check for common written numbers
    written_numbers = ['one', 'two', 'three', 'four', 'five', 'six', 
                      'seven', 'eight', 'nine', 'ten', 'first', 'second',
                      'third', 'top', 'best']
    has_written = any(re.search(r'\b' + num + r'\b', title.lower()) 
                      for num in written_numbers)
    
    return has_digits or has_written


def get_source_tier(source_name: Optional[str]) -> int:
    """
    Get the tier level of a source based on its name.
    
    Args:
        source_name: Name of the source
    
    Returns:
        Tier number (1, 2, 3, or 4 for unknown sources)
    """
    if not source_name:
        return 4
    
    # Check Tier 1 sources
    tier_1_names = [s['name'] for s in TIER_1_SOURCES]
    if source_name in tier_1_names:
        return 1
    
    # Check Tier 2 sources
    tier_2_names = [s['name'] for s in TIER_2_SOURCES]
    if source_name in tier_2_names:
        return 2
    
    # Check Tier 3 sources
    tier_3_names = [s['name'] for s in TIER_3_SOURCES]
    if source_name in tier_3_names:
        return 3
    
    # Unknown source defaults to Tier 4
    return 4


def calculate_keyword_score(article_dict: Dict[str, Any]) -> float:
    """
    Calculate keyword match score (0-3.0 points).
    
    Checks if article contains HIGH_VALUE_KEYWORDS in title or summary.
    
    Args:
        article_dict: Article dictionary
    
    Returns:
        Score from 0.0 to 3.0
    """
    title = article_dict.get('title', '')
    summary = article_dict.get('summary', '')
    
    combined_text = f"{title} {summary}".strip()
    
    matched_keywords = extract_keywords(combined_text)
    
    if not matched_keywords:
        logger.debug("No high-value keywords found")
        return 0.0
    
    # Score based on number of unique keywords found
    # 1-2 keywords: 1.5 points
    # 3-4 keywords: 2.5 points
    # 5+ keywords: 3.0 points
    num_keywords = len(matched_keywords)
    
    if num_keywords >= 5:
        score = 3.0
    elif num_keywords >= 3:
        score = 2.5
    elif num_keywords >= 1:
        score = 1.5
    else:
        score = 0.0
    
    logger.debug(f"Keyword score: {score} (found {num_keywords} keywords)")
    return score


def calculate_source_authority_score(article_dict: Dict[str, Any]) -> float:
    """
    Calculate source authority score (0-2.0 points).
    
    Scoring:
    - Tier 1: 2.0 points
    - Tier 2: 1.5 points
    - Tier 3: 2.0 points (specialized sources can be valuable)
    - Tier 4: 1.0 points
    
    Args:
        article_dict: Article dictionary
    
    Returns:
        Score from 0.0 to 2.0
    """
    source_name = article_dict.get('source', '')
    tier = get_source_tier(source_name)
    
    tier_scores = {
        1: 2.0,
        2: 1.5,
        3: 2.0,  # Specialized sources are valuable
        4: 1.0
    }
    
    score = tier_scores.get(tier, 1.0)
    logger.debug(f"Source authority score: {score} (Tier {tier}, source: {source_name})")
    return score


def calculate_engagement_score(article_dict: Dict[str, Any]) -> float:
    """
    Calculate engagement score (0-2.0 points).
    
    Normalizes upvotes and comments to a 0-2.0 scale.
    Uses logarithmic scaling to handle wide ranges.
    
    Args:
        article_dict: Article dictionary with 'engagement' key
    
    Returns:
        Score from 0.0 to 2.0
    """
    engagement = article_dict.get('engagement', {})
    
    # Handle both dict and direct access
    if isinstance(engagement, dict):
        upvotes = engagement.get('upvotes', 0) or 0
        comments = engagement.get('comments', 0) or 0
    else:
        upvotes = 0
        comments = 0
    
    # Normalize upvotes (assume max meaningful upvotes ~10000)
    # Use log scale: log(upvotes + 1) / log(10001) * 1.0
    if upvotes > 0:
        # Apply logarithmic scaling for better distribution
        upvote_score = min(1.0, math.log(upvotes + 1) / math.log(10001) * 1.0)
    else:
        upvote_score = 0.0
    
    # Normalize comments (assume max meaningful comments ~1000)
    # Use log scale: log(comments + 1) / log(1001) * 1.0
    if comments > 0:
        # Apply logarithmic scaling for better distribution
        comment_score = min(1.0, math.log(comments + 1) / math.log(1001) * 1.0)
    else:
        comment_score = 0.0
    
    # Combined score (upvotes weighted 60%, comments 40%)
    total_score = (upvote_score * 0.6 + comment_score * 0.4) * 2.0
    
    logger.debug(f"Engagement score: {total_score:.2f} (upvotes: {upvotes}, comments: {comments})")
    return total_score


def calculate_recency_score(article_dict: Dict[str, Any]) -> float:
    """
    Calculate recency score (0-1.5 points).
    
    Scoring:
    - Published within 24 hours: 1.5 points
    - Published within 48 hours: 0.75 points
    - Older: 0 points
    
    Args:
        article_dict: Article dictionary with 'date_published' key
    
    Returns:
        Score from 0.0 to 1.5
    """
    date_published = article_dict.get('date_published', '')
    
    if not date_published:
        logger.debug("No publication date found, recency score: 0")
        return 0.0
    
    try:
        # Try to parse ISO format
        if 'T' in date_published:
            pub_date = datetime.fromisoformat(date_published.replace('Z', '+00:00'))
        else:
            # Try common formats
            formats = [
                '%Y-%m-%d %H:%M:%S',
                '%Y-%m-%d',
                '%B %d, %Y',
                '%b %d, %Y',
            ]
            pub_date = None
            for fmt in formats:
                try:
                    pub_date = datetime.strptime(date_published.strip(), fmt)
                    break
                except ValueError:
                    continue
            
            if pub_date is None:
                logger.warning(f"Could not parse date: {date_published}")
                return 0.0
        
        # Calculate time difference
        now = datetime.now()
        if pub_date.tzinfo:
            # Handle timezone-aware datetime
            if now.tzinfo is None:
                now = now.replace(tzinfo=pub_date.tzinfo)
        else:
            # Assume UTC if no timezone
            if now.tzinfo:
                pub_date = pub_date.replace(tzinfo=now.tzinfo)
        
        time_diff = now - pub_date
        
        # Calculate score based on recency
        hours_ago = time_diff.total_seconds() / 3600
        
        if hours_ago <= 24:
            score = 1.5
        elif hours_ago <= 48:
            score = 0.75
        else:
            score = 0.0
        
        logger.debug(f"Recency score: {score} (published {hours_ago:.1f} hours ago)")
        return score
        
    except Exception as e:
        logger.warning(f"Error calculating recency score: {e}")
        return 0.0


def calculate_title_quality_score(article_dict: Dict[str, Any]) -> float:
    """
    Calculate title quality score (0-1.5 points).
    
    Checks for:
    - Numbers (0.5 points)
    - Action words (0.5 points)
    - Controversy terms (0.5 points)
    
    Args:
        article_dict: Article dictionary
    
    Returns:
        Score from 0.0 to 1.5
    """
    title = article_dict.get('title', '')
    
    if not title:
        return 0.0
    
    score = 0.0
    
    # Check for numbers
    if has_numbers(title):
        score += 0.5
        logger.debug("Title contains numbers (+0.5)")
    
    # Check for action words
    if has_action_words(title):
        score += 0.5
        logger.debug("Title contains action words (+0.5)")
    
    # Check for controversy words
    if has_controversy_words(title):
        score += 0.5
        logger.debug("Title contains controversy words (+0.5)")
    
    logger.debug(f"Title quality score: {score}")
    return score


def calculate_video_score(article_dict: Dict[str, Any]) -> float:
    """
    Calculate overall video potential score (0-10.0).
    
    Combines multiple scoring factors:
    - keyword_match (3.0 points): Contains HIGH_VALUE_KEYWORDS
    - source_authority (2.0 points): Based on source tier
    - engagement (2.0 points): Normalized upvotes/comments
    - recency (1.5 points): Published within 24/48 hours
    - title_quality (1.5 points): Numbers, action words, controversy
    
    Args:
        article_dict: Article dictionary with fields:
            - title (required)
            - url (required)
            - source (optional)
            - date_published (optional)
            - summary (optional)
            - engagement (optional dict with 'upvotes' and 'comments')
    
    Returns:
        Float score from 0.0 to 10.0
    
    Example:
        >>> article = {
        ...     'title': 'OpenAI launches GPT-5 with breakthrough features',
        ...     'source': 'TechCrunch',
        ...     'date_published': '2024-01-15T10:00:00',
        ...     'engagement': {'upvotes': 5000, 'comments': 200}
        ... }
        >>> calculate_video_score(article)
        8.5
    """
    logger.info(f"Calculating video score for article: {article_dict.get('title', 'N/A')[:50]}")
    
    # Calculate individual component scores
    keyword_score = calculate_keyword_score(article_dict)
    source_score = calculate_source_authority_score(article_dict)
    engagement_score = calculate_engagement_score(article_dict)
    recency_score = calculate_recency_score(article_dict)
    title_score = calculate_title_quality_score(article_dict)
    
    # Sum all scores (should be 0-10.0)
    total_score = (
        keyword_score +
        source_score +
        engagement_score +
        recency_score +
        title_score
    )
    
    # Apply video score boost for company announcements (if present)
    video_score_boost = article_dict.get('video_score_boost', 0.0)
    if video_score_boost > 0:
        total_score += video_score_boost
        logger.debug(f"Applied video score boost: +{video_score_boost:.2f}")
    
    # Ensure score is within bounds
    total_score = max(0.0, min(10.0, total_score))
    
    logger.info(
        f"Video score: {total_score:.2f} "
        f"(keywords: {keyword_score:.2f}, source: {source_score:.2f}, "
        f"engagement: {engagement_score:.2f}, recency: {recency_score:.2f}, "
        f"title: {title_score:.2f})"
    )
    
    return total_score


def is_high_priority(article_dict: Dict[str, Any]) -> bool:
    """
    Check if article is high priority (score >= 7.5).
    
    Args:
        article_dict: Article dictionary
    
    Returns:
        True if article score >= 7.5, False otherwise
    """
    score = calculate_video_score(article_dict)
    is_priority = score >= 7.5
    
    logger.debug(f"High priority check: {is_priority} (score: {score:.2f})")
    return is_priority


def filter_by_keywords(articles: List[Dict[str, Any]], 
                       required_keywords: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    """
    Filter articles by required keywords.
    
    If required_keywords is None, uses HIGH_VALUE_KEYWORDS from config.
    
    Args:
        articles: List of article dictionaries
        required_keywords: Optional list of keywords to filter by.
                         If None, uses HIGH_VALUE_KEYWORDS
    
    Returns:
        Filtered list of articles containing at least one required keyword
    """
    if not articles:
        return []
    
    if required_keywords is None:
        required_keywords = HIGH_VALUE_KEYWORDS
    
    if not required_keywords:
        logger.warning("No keywords provided for filtering, returning all articles")
        return articles
    
    filtered = []
    
    for article in articles:
        title = article.get('title', '')
        summary = article.get('summary', '')
        combined_text = f"{title} {summary}".lower()
        
        # Check if any required keyword is in the text
        for keyword in required_keywords:
            pattern = r'\b' + re.escape(keyword.lower()) + r'\b'
            if re.search(pattern, combined_text, re.IGNORECASE):
                filtered.append(article)
                break
    
    logger.info(f"Filtered {len(articles)} articles to {len(filtered)} with required keywords")
    return filtered


def rank_articles(articles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Rank articles by video_score in descending order.
    
    Calculates video_score for each article and sorts by score.
    Adds 'video_score' field to each article dictionary.
    
    Args:
        articles: List of article dictionaries
    
    Returns:
        Sorted list of articles (highest score first)
    """
    if not articles:
        return []
    
    # Calculate scores for all articles
    scored_articles = []
    for article in articles:
        score = calculate_video_score(article)
        # Create a copy to avoid modifying original
        scored_article = article.copy()
        scored_article['video_score'] = score
        scored_articles.append(scored_article)
    
    # Sort by score (descending)
    ranked = sorted(scored_articles, key=lambda x: x.get('video_score', 0.0), reverse=True)
    
    logger.info(f"Ranked {len(ranked)} articles by video score")
    return ranked

