"""
Deduplication utilities for article comparison.

This module provides functions for detecting duplicate articles based on
URL normalization and title similarity.
"""

import logging
from typing import Dict, Any, List
from difflib import SequenceMatcher
from urllib.parse import urlparse, urlunparse, parse_qs, urlencode

# Configure logging
logger = logging.getLogger(__name__)


def normalize_url(url: str) -> str:
    """
    Normalize URL for consistent comparison.
    
    This function:
    - Converts to lowercase
    - Removes fragments (#)
    - Removes trailing slashes
    - Normalizes query parameters (sorted)
    - Removes default ports (80, 443)
    - Converts scheme to lowercase
    
    Args:
        url: URL string to normalize
    
    Returns:
        Normalized URL string
    
    Examples:
        >>> normalize_url("https://example.com/article/?b=2&a=1#section")
        'https://example.com/article/?a=1&b=2'
        
        >>> normalize_url("HTTP://Example.com:80/path/")
        'http://example.com/path'
    """
    try:
        if not url or not isinstance(url, str):
            return ""
        
        # Parse URL
        parsed = urlparse(url.strip())
        
        # Normalize scheme (lowercase)
        scheme = parsed.scheme.lower() if parsed.scheme else ""
        
        # Normalize netloc (lowercase, remove default ports)
        netloc = parsed.netloc.lower() if parsed.netloc else ""
        if netloc:
            # Remove default ports
            if netloc.endswith(':80') and scheme in ('http', ''):
                netloc = netloc[:-3]
            elif netloc.endswith(':443') and scheme == 'https':
                netloc = netloc[:-4]
        
        # Normalize path (remove trailing slash, except for root)
        path = parsed.path.rstrip('/') if parsed.path != '/' else '/'
        
        # Normalize query parameters (sort keys)
        query = parsed.query
        if query:
            params = parse_qs(query, keep_blank_values=True)
            # Sort parameters and values
            sorted_params = sorted(params.items())
            query = urlencode(sorted_params, doseq=True)
        
        # Reconstruct URL (without fragment)
        normalized = urlunparse((scheme, netloc, path, parsed.params, query, ""))
        
        return normalized
    
    except Exception as e:
        logger.warning(f"Error normalizing URL '{url}': {e}")
        # Return original URL if normalization fails
        return url.strip().lower() if url else ""


def calculate_similarity(title1: str, title2: str) -> float:
    """
    Calculate similarity score between two titles using difflib.
    
    Uses SequenceMatcher to compute a similarity ratio between 0.0 and 1.0,
    where 1.0 means identical strings.
    
    Args:
        title1: First title string
        title2: Second title string
    
    Returns:
        Similarity score between 0.0 and 1.0 (1.0 = identical)
    
    Examples:
        >>> calculate_similarity("AI News Today", "AI News Today")
        1.0
        
        >>> calculate_similarity("AI News Today", "AI News Yesterday")
        0.75
        
        >>> calculate_similarity("Hello World", "Goodbye World")
        0.5
    """
    try:
        if not title1 or not title2:
            # If either is empty, return 0.0 unless both are empty
            return 1.0 if (not title1 and not title2) else 0.0
        
        # Normalize titles (lowercase, strip whitespace)
        normalized1 = title1.strip().lower()
        normalized2 = title2.strip().lower()
        
        # If identical after normalization, return 1.0
        if normalized1 == normalized2:
            return 1.0
        
        # Calculate similarity using SequenceMatcher
        matcher = SequenceMatcher(None, normalized1, normalized2)
        similarity = matcher.ratio()
        
        return similarity
    
    except Exception as e:
        logger.warning(f"Error calculating similarity between titles: {e}")
        # Return 0.0 on error (treat as different)
        return 0.0


def is_duplicate(article: Dict[str, Any], existing_articles: List[Dict[str, Any]], 
                 similarity_threshold: float = 0.9) -> bool:
    """
    Check if an article is a duplicate of any existing articles.
    
    Compares the article's URL and title against existing articles:
    - Exact URL match (after normalization) = duplicate
    - Title similarity >= threshold = duplicate
    
    Args:
        article: Article dictionary with 'url' and 'title' keys
        existing_articles: List of existing article dictionaries
        similarity_threshold: Minimum similarity score to consider duplicate (default: 0.9)
    
    Returns:
        True if duplicate found, False otherwise
    
    Examples:
        >>> article = {'url': 'https://example.com/news', 'title': 'AI Breakthrough'}
        >>> existing = [{'url': 'https://example.com/news', 'title': 'Other News'}]
        >>> is_duplicate(article, existing)
        True
        
        >>> article = {'url': 'https://example.com/news2', 'title': 'AI Breakthrough'}
        >>> existing = [{'url': 'https://example.com/news', 'title': 'AI Breakthrough'}]
        >>> is_duplicate(article, existing)
        True
    """
    try:
        # Validate input
        if not article or 'url' not in article or 'title' not in article:
            logger.warning("Article missing required 'url' or 'title' field")
            return False
        
        if not existing_articles:
            return False
        
        # Normalize article URL
        article_url = normalize_url(article['url'])
        article_title = article.get('title', '').strip()
        
        # Check against each existing article
        for existing in existing_articles:
            if not existing:
                continue
            
            # Check URL match (exact match after normalization)
            if 'url' in existing:
                existing_url = normalize_url(existing['url'])
                if article_url and existing_url and article_url == existing_url:
                    logger.debug(f"Duplicate found by URL: {article_url}")
                    return True
            
            # Check title similarity
            if 'title' in existing:
                existing_title = existing['title'].strip()
                if article_title and existing_title:
                    similarity = calculate_similarity(article_title, existing_title)
                    if similarity >= similarity_threshold:
                        logger.debug(f"Duplicate found by title similarity ({similarity:.2f}): {article_title[:50]}")
                        return True
        
        return False
    
    except Exception as e:
        logger.error(f"Error checking duplicate: {e}")
        # On error, return False (treat as not duplicate to avoid false positives)
        return False

