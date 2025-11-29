# Testing Suite for AI News WebCrawler

This directory contains comprehensive tests for the AI News WebCrawler project.

## Overview

The test suite includes:
- **test_scrapers.py**: Tests for all web scrapers (TechCrunch, HackerNews, VentureBeat, Verge, etc.)
- **test_storage.py**: Tests for database operations, JSON saving/loading, and duplicate detection
- **test_filters.py**: Tests for article scoring, keyword matching, and ranking algorithms
- **test_deduplicator.py**: Tests for URL normalization and duplicate article detection
- **fixtures/**: Sample HTML and JSON files used for testing

## Requirements

Install the required testing dependencies:

```bash
pip install -r requirements.txt
```

The requirements file includes:
- `pytest>=7.0.0`: Testing framework
- `pytest-cov>=4.0.0`: Coverage reporting
- `pytest-mock>=3.10.0`: Mocking utilities

## Running Tests

### Run All Tests

```bash
# From project root
pytest tests/

# Or with verbose output
pytest tests/ -v

# Or with coverage report
pytest tests/ --cov=src --cov-report=html
```

### Run Specific Test Files

```bash
# Test scrapers only
pytest tests/test_scrapers.py

# Test storage only
pytest tests/test_storage.py

# Test filters only
pytest tests/test_filters.py

# Test deduplicator only
pytest tests/test_deduplicator.py
```

### Run Specific Test Classes or Methods

```bash
# Run a specific test class
pytest tests/test_scrapers.py::TestTechCrunchScraper

# Run a specific test method
pytest tests/test_scrapers.py::TestTechCrunchScraper::test_extract_articles_with_valid_html

# Run tests matching a pattern
pytest tests/ -k "duplicate"
```

### Run with Coverage

Generate a coverage report to see how much of the codebase is covered by tests:

```bash
# Terminal report
pytest tests/ --cov=src --cov-report=term-missing

# HTML report (opens in browser)
pytest tests/ --cov=src --cov-report=html
open htmlcov/index.html  # On macOS/Linux
# or on Windows: start htmlcov/index.html
```

## Test Structure

### Test Organization

Each test file is organized into test classes that group related tests:

- **Test Classes**: Group related test methods
- **Test Methods**: Individual test cases (must start with `test_`)
- **Fixtures**: Reusable test data and mocks (defined in `conftest.py`)

### Fixtures

Common fixtures available in `conftest.py`:

- `fixtures_dir`: Path to test fixtures directory
- `temp_dir`: Temporary directory for test outputs
- `temp_db_path`: Path to temporary database file
- `sample_article`: Sample article dictionary
- `sample_articles_list`: List of sample articles
- `sample_techcrunch_html`: Sample TechCrunch HTML
- `sample_hackernews_html`: Sample HackerNews HTML
- `mock_requests_get`: Mock for HTTP requests
- `db_connection`: Test database connection

### Example Test

```python
def test_extract_articles_with_valid_html(sample_techcrunch_html):
    """Test article extraction from valid HTML."""
    scraper = TechCrunchScraper()
    soup = BeautifulSoup(sample_techcrunch_html, 'html.parser')
    articles = scraper.extract_articles(soup)
    
    assert len(articles) == 3
    assert all('title' in article for article in articles)
```

## Test Coverage Goals

The test suite aims for **80%+ code coverage**, testing:

### Scrapers (`test_scrapers.py`)
- ✅ Initialization of each scraper
- ✅ Article extraction from HTML
- ✅ Error handling (404, timeout, connection errors)
- ✅ Malformed HTML handling
- ✅ Data structure consistency
- ✅ Empty/None input handling

**Test Count**: ~30+ tests

### Storage (`test_storage.py`)
- ✅ Database initialization and table creation
- ✅ Duplicate detection (URL and title similarity)
- ✅ JSON file saving and loading
- ✅ Article insertion and retrieval
- ✅ Query functions (by date, high priority)
- ✅ Error handling

**Test Count**: ~25+ tests

### Filters (`test_filters.py`)
- ✅ Keyword extraction and matching
- ✅ Scoring algorithms (keyword, source, engagement, recency, title quality)
- ✅ Overall video score calculation
- ✅ High priority detection
- ✅ Article filtering by keywords
- ✅ Article ranking
- ✅ Edge cases (missing fields, None values)

**Test Count**: ~40+ tests

### Deduplicator (`test_deduplicator.py`)
- ✅ URL normalization (case, trailing slashes, fragments, query params)
- ✅ Title similarity calculation
- ✅ Duplicate detection by URL
- ✅ Duplicate detection by title similarity
- ✅ Edge cases and error handling

**Test Count**: ~25+ tests

**Total Test Count**: 120+ test cases

## Mocking External Dependencies

The test suite uses mocking to avoid making real HTTP requests:

```python
@patch('requests.get')
def test_get_page_success(mock_get):
    """Test successful page fetching."""
    mock_response = Mock()
    mock_response.text = "<html>Test</html>"
    mock_response.status_code = 200
    mock_get.return_value = mock_response
    
    scraper = TestScraper("Test", "https://example.com", 3600)
    html = scraper.get_page("https://example.com")
    
    assert html == "<html>Test</html>"
```

## Test Fixtures

Sample HTML and JSON files are stored in `tests/fixtures/`:

- `sample_techcrunch.html`: Sample TechCrunch article page HTML
- `sample_hackernews.html`: Sample HackerNews homepage HTML
- `sample_reddit.json`: Sample Reddit API response JSON

These fixtures are loaded in tests using pytest fixtures.

## Continuous Integration

To integrate tests into CI/CD:

```yaml
# Example GitHub Actions workflow
- name: Run tests
  run: |
    pip install -r requirements.txt
    pytest tests/ --cov=src --cov-report=xml

- name: Upload coverage
  uses: codecov/codecov-action@v3
  with:
    file: ./coverage.xml
```

## Troubleshooting

### Tests Failing Due to Missing Dependencies

```bash
pip install -r requirements.txt
```

### Database Lock Errors

Tests use temporary databases, but if you encounter lock errors:
- Ensure no other processes are using the test database
- Check that tests properly close database connections

### Import Errors

If you see import errors, ensure you're running tests from the project root:

```bash
# From project root
pytest tests/
```

### Fixtures Not Found

Ensure `conftest.py` is in the `tests/` directory and fixtures are properly defined.

## Writing New Tests

When adding new functionality, add corresponding tests:

1. **Add test methods** to appropriate test class or create new test class
2. **Use fixtures** from `conftest.py` when possible
3. **Mock external dependencies** (HTTP requests, file I/O, etc.)
4. **Test edge cases** (empty inputs, None values, errors)
5. **Document tests** with docstrings
6. **Follow naming convention**: `test_<functionality>_<scenario>`

Example:

```python
def test_new_feature_success():
    """Test new feature with valid input."""
    result = new_feature(valid_input)
    assert result == expected_output

def test_new_feature_invalid_input():
    """Test new feature with invalid input."""
    with pytest.raises(ValueError):
        new_feature(invalid_input)
```

## Contributing

When contributing tests:

1. Ensure all tests pass: `pytest tests/`
2. Maintain or improve coverage: `pytest tests/ --cov=src`
3. Follow existing test patterns and style
4. Add appropriate docstrings
5. Update this README if adding new test categories

