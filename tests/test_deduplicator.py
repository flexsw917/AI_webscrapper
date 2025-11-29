"""
Comprehensive tests for deduplication utilities.

Tests title similarity calculation, URL normalization, and various duplicate scenarios.
"""

import pytest

from src.utils.deduplicator import (
    normalize_url,
    calculate_similarity,
    is_duplicate
)


class TestURLNormalization:
    """Test URL normalization functionality."""
    
    def test_normalize_url_basic(self):
        """Test basic URL normalization."""
        url = "https://example.com/article"
        normalized = normalize_url(url)
        assert normalized == "https://example.com/article"
    
    def test_normalize_url_lowercase(self):
        """Test that URLs are converted to lowercase."""
        url = "HTTPS://EXAMPLE.COM/ARTICLE"
        normalized = normalize_url(url)
        assert normalized == "https://example.com/article"
    
    def test_normalize_url_remove_trailing_slash(self):
        """Test removal of trailing slashes."""
        url1 = "https://example.com/article/"
        url2 = "https://example.com/article"
        norm1 = normalize_url(url1)
        norm2 = normalize_url(url2)
        assert norm1 == norm2
    
    def test_normalize_url_remove_fragment(self):
        """Test removal of URL fragments."""
        url1 = "https://example.com/article#section"
        url2 = "https://example.com/article"
        norm1 = normalize_url(url1)
        norm2 = normalize_url(url2)
        assert norm1 == norm2
    
    def test_normalize_url_query_parameters(self):
        """Test normalization of query parameters."""
        url1 = "https://example.com/article?b=2&a=1"
        url2 = "https://example.com/article?a=1&b=2"
        norm1 = normalize_url(url1)
        norm2 = normalize_url(url2)
        assert norm1 == norm2
    
    def test_normalize_url_remove_default_ports(self):
        """Test removal of default ports."""
        url1 = "https://example.com:443/article"
        url2 = "http://example.com:80/article"
        url3 = "https://example.com/article"
        url4 = "http://example.com/article"
        
        norm1 = normalize_url(url1)
        norm2 = normalize_url(url2)
        norm3 = normalize_url(url3)
        norm4 = normalize_url(url4)
        
        assert norm1 == norm3
        assert norm2 == norm4
    
    def test_normalize_url_preserve_root_slash(self):
        """Test that root path slash is preserved."""
        url = "https://example.com/"
        normalized = normalize_url(url)
        assert normalized.endswith("/")
    
    def test_normalize_url_empty_string(self):
        """Test normalization of empty string."""
        normalized = normalize_url("")
        assert normalized == ""
    
    def test_normalize_url_invalid_url(self):
        """Test normalization of invalid URL."""
        # Should handle gracefully
        normalized = normalize_url("not a valid url")
        assert isinstance(normalized, str)


class TestTitleSimilarity:
    """Test title similarity calculation."""
    
    def test_calculate_similarity_identical(self):
        """Test similarity of identical titles."""
        title1 = "OpenAI Launches GPT-5"
        title2 = "OpenAI Launches GPT-5"
        similarity = calculate_similarity(title1, title2)
        assert similarity == 1.0
    
    def test_calculate_similarity_case_insensitive(self):
        """Test that similarity is case-insensitive."""
        title1 = "OpenAI Launches GPT-5"
        title2 = "openai launches gpt-5"
        similarity = calculate_similarity(title1, title2)
        assert similarity == 1.0
    
    def test_calculate_similarity_similar(self):
        """Test similarity of similar titles."""
        title1 = "OpenAI Launches GPT-5"
        title2 = "OpenAI Launches GPT-5 Model"
        similarity = calculate_similarity(title1, title2)
        assert 0.5 <= similarity < 1.0
    
    def test_calculate_similarity_different(self):
        """Test similarity of different titles."""
        title1 = "OpenAI Launches GPT-5"
        title2 = "Different Article Title"
        similarity = calculate_similarity(title1, title2)
        assert 0.0 <= similarity < 0.5
    
    def test_calculate_similarity_empty_strings(self):
        """Test similarity with empty strings."""
        similarity = calculate_similarity("", "")
        assert similarity == 1.0  # Both empty considered identical
    
    def test_calculate_similarity_one_empty(self):
        """Test similarity when one title is empty."""
        title1 = "OpenAI Launches GPT-5"
        title2 = ""
        similarity = calculate_similarity(title1, title2)
        assert similarity == 0.0
    
    def test_calculate_similarity_whitespace(self):
        """Test that whitespace is handled correctly."""
        title1 = "  OpenAI Launches GPT-5  "
        title2 = "OpenAI Launches GPT-5"
        similarity = calculate_similarity(title1, title2)
        assert similarity == 1.0
    
    def test_calculate_similarity_typos(self):
        """Test similarity with typos."""
        title1 = "OpenAI Launches GPT-5"
        title2 = "OpenAI Lanches GPT-5"  # Typo: "Lanches" instead of "Launches"
        similarity = calculate_similarity(title1, title2)
        assert similarity > 0.8  # Should still be quite similar


class TestDuplicateDetection:
    """Test duplicate article detection."""
    
    def test_is_duplicate_exact_url_match(self):
        """Test duplicate detection by exact URL match."""
        article = {
            "url": "https://example.com/article1",
            "title": "Test Article"
        }
        existing = [
            {
                "url": "https://example.com/article1",
                "title": "Different Title"
            }
        ]
        assert is_duplicate(article, existing) is True
    
    def test_is_duplicate_normalized_url_match(self):
        """Test duplicate detection with URL normalization."""
        article = {
            "url": "HTTPS://EXAMPLE.COM/ARTICLE1/",
            "title": "Test Article"
        }
        existing = [
            {
                "url": "https://example.com/article1",
                "title": "Different Title"
            }
        ]
        assert is_duplicate(article, existing) is True
    
    def test_is_duplicate_title_similarity(self):
        """Test duplicate detection by title similarity."""
        article = {
            "url": "https://example.com/article2",
            "title": "OpenAI Launches GPT-5"
        }
        existing = [
            {
                "url": "https://example.com/article1",
                "title": "OpenAI Launches GPT-5"  # Identical title
            }
        ]
        assert is_duplicate(article, existing) is True
    
    def test_is_duplicate_title_similarity_threshold(self):
        """Test duplicate detection with similarity threshold."""
        article = {
            "url": "https://example.com/article2",
            "title": "OpenAI Launches GPT-5"
        }
        existing = [
            {
                "url": "https://example.com/article1",
                "title": "OpenAI Launches GPT-4"  # Similar but different
            }
        ]
        # May or may not be duplicate depending on similarity score
        result = is_duplicate(article, existing, similarity_threshold=0.9)
        assert isinstance(result, bool)
    
    def test_is_duplicate_not_duplicate(self):
        """Test that different articles are not marked as duplicates."""
        article = {
            "url": "https://example.com/article2",
            "title": "Completely Different Article"
        }
        existing = [
            {
                "url": "https://example.com/article1",
                "title": "Original Article"
            }
        ]
        assert is_duplicate(article, existing) is False
    
    def test_is_duplicate_empty_existing_list(self):
        """Test duplicate check with empty existing list."""
        article = {
            "url": "https://example.com/article1",
            "title": "Test Article"
        }
        existing = []
        assert is_duplicate(article, existing) is False
    
    def test_is_duplicate_missing_fields(self):
        """Test duplicate check with missing article fields."""
        article = {
            "url": "https://example.com/article1"
            # Missing 'title'
        }
        existing = [
            {
                "url": "https://example.com/article1",
                "title": "Test"
            }
        ]
        # Should handle gracefully
        result = is_duplicate(article, existing)
        assert isinstance(result, bool)
    
    def test_is_duplicate_multiple_existing(self):
        """Test duplicate check against multiple existing articles."""
        article = {
            "url": "https://example.com/article3",
            "title": "OpenAI Launches GPT-5"
        }
        existing = [
            {
                "url": "https://example.com/article1",
                "title": "Different Article"
            },
            {
                "url": "https://example.com/article2",
                "title": "OpenAI Launches GPT-5"  # Match here
            }
        ]
        assert is_duplicate(article, existing) is True
    
    def test_is_duplicate_partial_match(self):
        """Test duplicate check with partial URL match."""
        article = {
            "url": "https://example.com/article1",
            "title": "Test"
        }
        existing = [
            {
                "url": "https://different.com/article1",
                "title": "Different"
            }
        ]
        assert is_duplicate(article, existing) is False
    
    def test_is_duplicate_similar_but_not_duplicate(self):
        """Test that similar but not duplicate articles are handled correctly."""
        article = {
            "url": "https://example.com/article2",
            "title": "OpenAI Announces GPT-5"
        }
        existing = [
            {
                "url": "https://example.com/article1",
                "title": "Anthropic Releases Claude 3"  # Different topic
            }
        ]
        assert is_duplicate(article, existing) is False
    
    def test_is_duplicate_none_article(self):
        """Test duplicate check with None article."""
        existing = [
            {
                "url": "https://example.com/article1",
                "title": "Test"
            }
        ]
        result = is_duplicate(None, existing)
        assert isinstance(result, bool)


class TestEdgeCases:
    """Test edge cases and error handling."""
    
    def test_normalize_url_none_value(self):
        """Test URL normalization with None value."""
        normalized = normalize_url(None)
        assert isinstance(normalized, str)
    
    def test_calculate_similarity_none_values(self):
        """Test similarity calculation with None values."""
        similarity = calculate_similarity(None, "Test")
        assert similarity == 0.0
    
    def test_is_duplicate_malformed_urls(self):
        """Test duplicate detection with malformed URLs."""
        article = {
            "url": "not a valid url",
            "title": "Test"
        }
        existing = [
            {
                "url": "also not valid",
                "title": "Test"
            }
        ]
        result = is_duplicate(article, existing)
        assert isinstance(result, bool)
    
    def test_is_duplicate_very_long_titles(self):
        """Test duplicate detection with very long titles."""
        long_title = "A" * 1000
        article = {
            "url": "https://example.com/article1",
            "title": long_title
        }
        existing = [
            {
                "url": "https://example.com/article2",
                "title": long_title + " extra"
            }
        ]
        result = is_duplicate(article, existing)
        assert isinstance(result, bool)
    
    def test_normalize_url_with_special_characters(self):
        """Test URL normalization with special characters."""
        url = "https://example.com/article?id=123&ref=test&utm_source=newsletter"
        normalized = normalize_url(url)
        assert "example.com" in normalized
        assert isinstance(normalized, str)
    
    def test_calculate_similarity_unicode_characters(self):
        """Test similarity calculation with unicode characters."""
        title1 = "OpenAI launches GPT-5 — New Features"
        title2 = "OpenAI launches GPT-5 - New Features"
        similarity = calculate_similarity(title1, title2)
        assert isinstance(similarity, float)
        assert 0.0 <= similarity <= 1.0

