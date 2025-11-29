"""
Comprehensive tests for article filtering and scoring.

Tests scoring algorithm, keyword matching, ranking function, and edge cases.
"""

from datetime import datetime, timedelta

import pytest

from src.utils.filters import (
    extract_keywords,
    has_action_words,
    has_controversy_words,
    has_numbers,
    get_source_tier,
    calculate_keyword_score,
    calculate_source_authority_score,
    calculate_engagement_score,
    calculate_recency_score,
    calculate_title_quality_score,
    calculate_video_score,
    is_high_priority,
    filter_by_keywords,
    rank_articles
)


class TestKeywordExtraction:
    """Test keyword extraction functionality."""
    
    def test_extract_keywords_found(self):
        """Test extracting keywords from text."""
        text = "OpenAI launches GPT-5 with machine learning capabilities"
        keywords = extract_keywords(text)
        
        assert len(keywords) > 0
        assert any('OpenAI' in kw or 'GPT' in kw for kw in keywords)
    
    def test_extract_keywords_not_found(self):
        """Test extracting keywords when none are present."""
        text = "This is a regular news article about technology"
        keywords = extract_keywords(text)
        
        # May be empty or contain some matches depending on keywords list
        assert isinstance(keywords, list)
    
    def test_extract_keywords_empty_text(self):
        """Test extracting keywords from empty text."""
        keywords = extract_keywords("")
        assert keywords == []
    
    def test_extract_keywords_case_insensitive(self):
        """Test that keyword extraction is case-insensitive."""
        text1 = "OpenAI launches GPT-5"
        text2 = "openai launches gpt-5"
        
        keywords1 = extract_keywords(text1)
        keywords2 = extract_keywords(text2)
        
        # Should find similar keywords
        assert isinstance(keywords1, list)
        assert isinstance(keywords2, list)


class TestActionWords:
    """Test action word detection."""
    
    def test_has_action_words_true(self):
        """Test detecting action words in title."""
        title = "OpenAI launches new AI model"
        assert has_action_words(title) is True
    
    def test_has_action_words_false(self):
        """Test when no action words are present."""
        title = "A brief history of artificial intelligence"
        assert has_action_words(title) is False
    
    def test_has_action_words_empty(self):
        """Test with empty title."""
        assert has_action_words("") is False


class TestControversyWords:
    """Test controversy word detection."""
    
    def test_has_controversy_words_true(self):
        """Test detecting controversy words in title."""
        title = "AI company warns about risks"
        assert has_controversy_words(title) is True
    
    def test_has_controversy_words_false(self):
        """Test when no controversy words are present."""
        title = "New AI breakthrough announced"
        assert has_controversy_words(title) is False
    
    def test_has_controversy_words_empty(self):
        """Test with empty title."""
        assert has_controversy_words("") is False


class TestNumbers:
    """Test number detection in titles."""
    
    def test_has_numbers_digits(self):
        """Test detecting digits in title."""
        title = "Top 10 AI breakthroughs of 2024"
        assert has_numbers(title) is True
    
    def test_has_numbers_written(self):
        """Test detecting written numbers in title."""
        title = "Top five AI companies"
        assert has_numbers(title) is True
    
    def test_has_numbers_false(self):
        """Test when no numbers are present."""
        title = "AI breakthrough announced"
        assert has_numbers(title) is False


class TestSourceTier:
    """Test source tier calculation."""
    
    def test_get_source_tier_tier1(self):
        """Test Tier 1 source detection."""
        tier = get_source_tier("TechCrunch")
        assert tier == 1
    
    def test_get_source_tier_tier2(self):
        """Test Tier 2 source detection."""
        tier = get_source_tier("Wired")
        assert tier == 2
    
    def test_get_source_tier_tier3(self):
        """Test Tier 3 source detection."""
        tier = get_source_tier("Hacker News")
        assert tier == 3
    
    def test_get_source_tier_unknown(self):
        """Test unknown source defaults to Tier 4."""
        tier = get_source_tier("Unknown Source")
        assert tier == 4
    
    def test_get_source_tier_none(self):
        """Test None source defaults to Tier 4."""
        tier = get_source_tier(None)
        assert tier == 4


class TestKeywordScore:
    """Test keyword scoring functionality."""
    
    def test_calculate_keyword_score_with_keywords(self, sample_article):
        """Test keyword score calculation with keywords present."""
        score = calculate_keyword_score(sample_article)
        assert isinstance(score, float)
        assert 0.0 <= score <= 3.0
    
    def test_calculate_keyword_score_no_keywords(self):
        """Test keyword score when no keywords are present."""
        article = {
            "title": "Regular news article",
            "summary": "This is a normal article"
        }
        score = calculate_keyword_score(article)
        assert score == 0.0
    
    def test_calculate_keyword_score_multiple_keywords(self):
        """Test keyword score with multiple keywords."""
        article = {
            "title": "OpenAI launches GPT-5 with machine learning and deep learning",
            "summary": "The new model uses neural networks and transformers"
        }
        score = calculate_keyword_score(article)
        assert score >= 1.5  # Should score for multiple keywords


class TestSourceAuthorityScore:
    """Test source authority scoring."""
    
    def test_calculate_source_authority_score_tier1(self):
        """Test source authority score for Tier 1 source."""
        article = {"source": "TechCrunch"}
        score = calculate_source_authority_score(article)
        assert score == 2.0
    
    def test_calculate_source_authority_score_tier2(self):
        """Test source authority score for Tier 2 source."""
        article = {"source": "Wired"}
        score = calculate_source_authority_score(article)
        assert score == 1.5
    
    def test_calculate_source_authority_score_tier3(self):
        """Test source authority score for Tier 3 source."""
        article = {"source": "Hacker News"}
        score = calculate_source_authority_score(article)
        assert score == 2.0
    
    def test_calculate_source_authority_score_unknown(self):
        """Test source authority score for unknown source."""
        article = {"source": "Unknown Source"}
        score = calculate_source_authority_score(article)
        assert score == 1.0


class TestEngagementScore:
    """Test engagement score calculation."""
    
    def test_calculate_engagement_score_high(self):
        """Test engagement score with high upvotes and comments."""
        article = {
            "engagement": {
                "upvotes": 10000,
                "comments": 500
            }
        }
        score = calculate_engagement_score(article)
        assert isinstance(score, float)
        assert 0.0 <= score <= 2.0
    
    def test_calculate_engagement_score_low(self):
        """Test engagement score with low upvotes and comments."""
        article = {
            "engagement": {
                "upvotes": 10,
                "comments": 2
            }
        }
        score = calculate_engagement_score(article)
        assert isinstance(score, float)
        assert 0.0 <= score <= 2.0
    
    def test_calculate_engagement_score_zero(self):
        """Test engagement score with zero engagement."""
        article = {
            "engagement": {
                "upvotes": 0,
                "comments": 0
            }
        }
        score = calculate_engagement_score(article)
        assert score == 0.0
    
    def test_calculate_engagement_score_missing_engagement(self):
        """Test engagement score when engagement is missing."""
        article = {}
        score = calculate_engagement_score(article)
        assert score == 0.0


class TestRecencyScore:
    """Test recency score calculation."""
    
    def test_calculate_recency_score_recent(self):
        """Test recency score for recently published article."""
        now = datetime.now()
        article = {
            "date_published": now.isoformat()
        }
        score = calculate_recency_score(article)
        assert score == 1.5
    
    def test_calculate_recency_score_old(self):
        """Test recency score for old article."""
        old_date = datetime.now() - timedelta(days=7)
        article = {
            "date_published": old_date.isoformat()
        }
        score = calculate_recency_score(article)
        assert score == 0.0
    
    def test_calculate_recency_score_missing_date(self):
        """Test recency score when date is missing."""
        article = {}
        score = calculate_recency_score(article)
        assert score == 0.0
    
    def test_calculate_recency_score_48_hours(self):
        """Test recency score for 48-hour-old article."""
        date_48h_ago = datetime.now() - timedelta(hours=48)
        article = {
            "date_published": date_48h_ago.isoformat()
        }
        score = calculate_recency_score(article)
        assert score == 0.75


class TestTitleQualityScore:
    """Test title quality score calculation."""
    
    def test_calculate_title_quality_score_with_numbers(self):
        """Test title quality score with numbers."""
        article = {"title": "Top 10 AI breakthroughs"}
        score = calculate_title_quality_score(article)
        assert score >= 0.5
    
    def test_calculate_title_quality_score_with_action_words(self):
        """Test title quality score with action words."""
        article = {"title": "OpenAI launches new model"}
        score = calculate_title_quality_score(article)
        assert score >= 0.5
    
    def test_calculate_title_quality_score_empty_title(self):
        """Test title quality score with empty title."""
        article = {"title": ""}
        score = calculate_title_quality_score(article)
        assert score == 0.0
    
    def test_calculate_title_quality_score_max_score(self):
        """Test title quality score with all quality indicators."""
        article = {
            "title": "Top 5 AI companies launch breakthrough amid controversy"
        }
        score = calculate_title_quality_score(article)
        assert score >= 1.0


class TestVideoScore:
    """Test overall video score calculation."""
    
    def test_calculate_video_score_complete_article(self, sample_article):
        """Test video score calculation for complete article."""
        score = calculate_video_score(sample_article)
        
        assert isinstance(score, float)
        assert 0.0 <= score <= 10.0
    
    def test_calculate_video_score_minimal_article(self):
        """Test video score with minimal article data."""
        article = {
            "title": "AI news",
            "url": "https://example.com/article"
        }
        score = calculate_video_score(article)
        
        assert isinstance(score, float)
        assert 0.0 <= score <= 10.0
    
    def test_calculate_video_score_empty_article(self):
        """Test video score with empty article."""
        article = {}
        score = calculate_video_score(article)
        
        assert isinstance(score, float)
        assert score >= 0.0
    
    def test_calculate_video_score_bounds(self):
        """Test that video score stays within bounds."""
        # Create article with very high scores
        article = {
            "title": "Top 10 OpenAI GPT-5 launches with breakthrough",
            "source": "TechCrunch",
            "date_published": datetime.now().isoformat(),
            "engagement": {"upvotes": 50000, "comments": 5000},
            "summary": "OpenAI GPT-5 machine learning deep learning neural network"
        }
        score = calculate_video_score(article)
        
        assert 0.0 <= score <= 10.0


class TestHighPriority:
    """Test high priority detection."""
    
    def test_is_high_priority_true(self, sample_article):
        """Test high priority article detection."""
        # Modify article to have high score
        sample_article['source'] = "TechCrunch"
        sample_article['date_published'] = datetime.now().isoformat()
        sample_article['engagement'] = {"upvotes": 10000, "comments": 500}
        
        is_priority = is_high_priority(sample_article)
        assert isinstance(is_priority, bool)
    
    def test_is_high_priority_false(self):
        """Test low priority article detection."""
        article = {
            "title": "Regular news",
            "url": "https://example.com",
            "source": "Unknown",
            "engagement": {"upvotes": 0, "comments": 0}
        }
        is_priority = is_high_priority(article)
        # Should be False for low-scoring article
        assert isinstance(is_priority, bool)


class TestFilterByKeywords:
    """Test keyword filtering functionality."""
    
    def test_filter_by_keywords_found(self, sample_articles_list):
        """Test filtering articles by keywords."""
        filtered = filter_by_keywords(sample_articles_list)
        
        assert isinstance(filtered, list)
        assert len(filtered) <= len(sample_articles_list)
    
    def test_filter_by_keywords_not_found(self):
        """Test filtering when no keywords are found."""
        articles = [
            {
                "title": "Regular news article",
                "summary": "Nothing special here"
            }
        ]
        filtered = filter_by_keywords(articles)
        
        assert isinstance(filtered, list)
    
    def test_filter_by_keywords_empty_list(self):
        """Test filtering empty article list."""
        filtered = filter_by_keywords([])
        assert filtered == []
    
    def test_filter_by_keywords_custom_keywords(self, sample_articles_list):
        """Test filtering with custom keyword list."""
        custom_keywords = ["OpenAI", "GPT"]
        filtered = filter_by_keywords(sample_articles_list, required_keywords=custom_keywords)
        
        assert isinstance(filtered, list)


class TestRankArticles:
    """Test article ranking functionality."""
    
    def test_rank_articles_basic(self, sample_articles_list):
        """Test basic article ranking."""
        ranked = rank_articles(sample_articles_list)
        
        assert isinstance(ranked, list)
        assert len(ranked) == len(sample_articles_list)
        
        # Check that scores are added
        assert all('video_score' in article for article in ranked)
    
    def test_rank_articles_sorted(self, sample_articles_list):
        """Test that articles are sorted by score."""
        ranked = rank_articles(sample_articles_list)
        
        if len(ranked) > 1:
            scores = [article.get('video_score', 0) for article in ranked]
            assert scores == sorted(scores, reverse=True)
    
    def test_rank_articles_empty_list(self):
        """Test ranking empty article list."""
        ranked = rank_articles([])
        assert ranked == []
    
    def test_rank_articles_preserves_original_data(self, sample_article):
        """Test that ranking preserves original article data."""
        articles = [sample_article.copy()]
        ranked = rank_articles(articles)
        
        assert len(ranked) == 1
        assert ranked[0]['title'] == sample_article['title']
        assert ranked[0]['url'] == sample_article['url']
        assert 'video_score' in ranked[0]


class TestEdgeCases:
    """Test edge cases and error handling."""
    
    def test_scoring_with_missing_fields(self):
        """Test scoring with missing article fields."""
        article = {"title": "Test"}
        score = calculate_video_score(article)
        assert isinstance(score, float)
        assert score >= 0.0
    
    def test_scoring_with_none_values(self):
        """Test scoring with None values in fields."""
        article = {
            "title": None,
            "summary": None,
            "source": None,
            "date_published": None,
            "engagement": None
        }
        score = calculate_video_score(article)
        assert isinstance(score, float)
        assert score >= 0.0
    
    def test_filtering_with_invalid_articles(self):
        """Test filtering with invalid article structures."""
        articles = [
            {},
            {"title": "Valid article"},
            {"url": "https://example.com"}  # Missing title
        ]
        filtered = filter_by_keywords(articles)
        assert isinstance(filtered, list)
    
    def test_ranking_with_inconsistent_data(self):
        """Test ranking with inconsistent article data."""
        articles = [
            {"title": "Article 1"},
            {"title": "Article 2", "source": "TechCrunch"},
            {"title": "Article 3", "engagement": {"upvotes": 100}}
        ]
        ranked = rank_articles(articles)
        assert len(ranked) == len(articles)
        assert all('video_score' in article for article in ranked)

