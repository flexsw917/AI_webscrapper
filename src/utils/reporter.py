"""
Report generation utilities for AI News WebCrawler.

This module provides functions for generating daily reports, HTML summaries,
and parsing scraping statistics from logs.
"""

import json
import logging
import re
from datetime import datetime, date, timezone
from pathlib import Path
from typing import Dict, List, Any, Optional

from config import OUTPUT_DIR, LOG_FILE
from src.utils.storage import get_articles_by_date, get_high_priority_articles

# Initialize logger
logger = logging.getLogger(__name__)


def generate_daily_report(db_path: Path, report_date: Optional[date] = None) -> Optional[Path]:
    """
    Create summary report for a specific date.
    
    Generates a report containing:
    - Total articles scraped
    - Articles by source
    - Top 10 articles by score
    
    Args:
        db_path: Path to SQLite database
        report_date: Date to generate report for. If None, uses today's date.
        
    Returns:
        Path to the generated report file, or None if generation failed
    """
    try:
        if report_date is None:
            report_date = datetime.now(timezone.utc).date()
        
        logger.info(f"Generating daily report for {report_date}")
        
        # Get articles for the date
        articles = get_articles_by_date(db_path, report_date)
        
        if not articles:
            logger.warning(f"No articles found for {report_date}")
            return None
        
        # Calculate statistics
        total_articles = len(articles)
        
        # Count by source
        articles_by_source: Dict[str, int] = {}
        for article in articles:
            source = article.get('source', 'Unknown')
            articles_by_source[source] = articles_by_source.get(source, 0) + 1
        
        # Get top 10 by score
        scored_articles = [
            article for article in articles
            if article.get('score') is not None
        ]
        top_10 = sorted(
            scored_articles,
            key=lambda x: x.get('score', 0.0),
            reverse=True
        )[:10]
        
        # Get high-priority articles
        high_priority = get_high_priority_articles(db_path, min_score=7.5, days=1)
        high_priority_today = [
            article for article in high_priority
            if article.get('date_scraped', '').startswith(str(report_date))
        ]
        
        # Build report data
        report_data = {
            'date': report_date.isoformat(),
            'generated_at': datetime.now(timezone.utc).isoformat(),
            'summary': {
                'total_articles': total_articles,
                'high_priority_count': len(high_priority_today),
                'sources_count': len(articles_by_source),
                'top_score': max(
                    (article.get('score', 0.0) for article in articles),
                    default=0.0
                )
            },
            'articles_by_source': articles_by_source,
            'top_10_articles': [
                {
                    'title': article.get('title', 'N/A'),
                    'url': article.get('url', 'N/A'),
                    'source': article.get('source', 'N/A'),
                    'score': article.get('score', 0.0),
                    'date_published': article.get('date_published', 'N/A')
                }
                for article in top_10
            ],
            'high_priority_articles': [
                {
                    'title': article.get('title', 'N/A'),
                    'url': article.get('url', 'N/A'),
                    'source': article.get('source', 'N/A'),
                    'score': article.get('score', 0.0),
                    'date_published': article.get('date_published', 'N/A')
                }
                for article in high_priority_today[:20]  # Top 20 high-priority
            ]
        }
        
        # Save JSON report
        output_dir = Path(OUTPUT_DIR)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        json_filename = f"daily_report_{report_date.isoformat()}.json"
        json_path = output_dir / json_filename
        
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"JSON report saved: {json_path}")
        
        # Generate HTML report
        html_filename = f"daily_report_{report_date.isoformat()}.html"
        html_path = output_dir / html_filename
        
        create_html_report(report_data, html_path)
        
        logger.info(f"Daily report generated: {html_path}")
        return html_path
        
    except Exception as e:
        logger.error(f"Error generating daily report: {e}", exc_info=True)
        return None


def create_html_report(report_data: Dict[str, Any], output_path: Path) -> bool:
    """
    Generate readable HTML summary report.
    
    Args:
        report_data: Dictionary containing report data from generate_daily_report()
        output_path: Path where HTML file should be saved
        
    Returns:
        True if successful, False otherwise
    """
    try:
        date_str = report_data.get('date', 'Unknown')
        summary = report_data.get('summary', {})
        articles_by_source = report_data.get('articles_by_source', {})
        top_10 = report_data.get('top_10_articles', [])
        high_priority = report_data.get('high_priority_articles', [])
        
        # Generate HTML
        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Daily Report - {date_str}</title>
    <style>
        * {{
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            line-height: 1.6;
            color: #333;
            background: #f5f5f5;
            padding: 20px;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }}
        h1 {{
            color: #2c3e50;
            border-bottom: 3px solid #3498db;
            padding-bottom: 10px;
            margin-bottom: 30px;
        }}
        h2 {{
            color: #34495e;
            margin-top: 30px;
            margin-bottom: 15px;
            padding-bottom: 5px;
            border-bottom: 2px solid #ecf0f1;
        }}
        .summary {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        .summary-card {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 8px;
            text-align: center;
        }}
        .summary-card h3 {{
            font-size: 14px;
            opacity: 0.9;
            margin-bottom: 10px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        .summary-card .value {{
            font-size: 32px;
            font-weight: bold;
            margin-top: 5px;
        }}
        .source-stats {{
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
            gap: 10px;
            margin-bottom: 30px;
        }}
        .source-item {{
            background: #ecf0f1;
            padding: 15px;
            border-radius: 5px;
            text-align: center;
        }}
        .source-item .source-name {{
            font-weight: bold;
            color: #2c3e50;
            margin-bottom: 5px;
        }}
        .source-item .source-count {{
            font-size: 24px;
            color: #3498db;
        }}
        .article-list {{
            list-style: none;
        }}
        .article-item {{
            background: #f8f9fa;
            padding: 15px;
            margin-bottom: 10px;
            border-radius: 5px;
            border-left: 4px solid #3498db;
            transition: transform 0.2s;
        }}
        .article-item:hover {{
            transform: translateX(5px);
            box-shadow: 0 2px 5px rgba(0,0,0,0.1);
        }}
        .article-item .article-title {{
            font-weight: bold;
            color: #2c3e50;
            margin-bottom: 8px;
            font-size: 16px;
        }}
        .article-item .article-title a {{
            color: #2c3e50;
            text-decoration: none;
        }}
        .article-item .article-title a:hover {{
            color: #3498db;
            text-decoration: underline;
        }}
        .article-meta {{
            display: flex;
            gap: 15px;
            flex-wrap: wrap;
            font-size: 14px;
            color: #7f8c8d;
        }}
        .article-meta span {{
            display: flex;
            align-items: center;
        }}
        .score-badge {{
            background: #3498db;
            color: white;
            padding: 3px 8px;
            border-radius: 12px;
            font-weight: bold;
            font-size: 12px;
        }}
        .score-high {{
            background: #e74c3c;
        }}
        .score-medium {{
            background: #f39c12;
        }}
        .score-low {{
            background: #95a5a6;
        }}
        .high-priority-section {{
            background: #fff3cd;
            padding: 20px;
            border-radius: 5px;
            border-left: 4px solid #ffc107;
            margin-bottom: 30px;
        }}
        .footer {{
            text-align: center;
            color: #7f8c8d;
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ecf0f1;
        }}
    </style>
</head>
<body>
    <div class="container">
        <h1>📊 Daily Scraping Report - {date_str}</h1>
        
        <div class="summary">
            <div class="summary-card">
                <h3>Total Articles</h3>
                <div class="value">{summary.get('total_articles', 0)}</div>
            </div>
            <div class="summary-card">
                <h3>High Priority</h3>
                <div class="value">{summary.get('high_priority_count', 0)}</div>
            </div>
            <div class="summary-card">
                <h3>Sources</h3>
                <div class="value">{summary.get('sources_count', 0)}</div>
            </div>
            <div class="summary-card">
                <h3>Top Score</h3>
                <div class="value">{summary.get('top_score', 0.0):.1f}</div>
            </div>
        </div>
        
        <h2>📰 Articles by Source</h2>
        <div class="source-stats">
"""
        
        # Add source statistics
        for source_name, count in sorted(articles_by_source.items(), key=lambda x: x[1], reverse=True):
            html_content += f"""
            <div class="source-item">
                <div class="source-name">{source_name}</div>
                <div class="source-count">{count}</div>
            </div>
"""
        
        html_content += """
        </div>
"""
        
        # High-priority articles section
        if high_priority:
            html_content += f"""
        <div class="high-priority-section">
            <h2>🔥 High Priority Articles (Score ≥ 7.5)</h2>
            <ul class="article-list">
"""
            for article in high_priority:
                score = article.get('score', 0.0)
                score_class = 'score-high' if score >= 8.0 else 'score-medium' if score >= 7.5 else 'score-low'
                html_content += f"""
                <li class="article-item">
                    <div class="article-title">
                        <a href="{article.get('url', '#')}" target="_blank">{article.get('title', 'N/A')}</a>
                    </div>
                    <div class="article-meta">
                        <span><strong>Source:</strong> {article.get('source', 'N/A')}</span>
                        <span><strong>Score:</strong> <span class="score-badge {score_class}">{score:.2f}</span></span>
                        <span><strong>Published:</strong> {article.get('date_published', 'N/A')}</span>
                    </div>
                </li>
"""
            html_content += """
            </ul>
        </div>
"""
        
        # Top 10 articles section
        html_content += """
        <h2>⭐ Top 10 Articles by Score</h2>
        <ul class="article-list">
"""
        for article in top_10:
            score = article.get('score', 0.0)
            score_class = 'score-high' if score >= 8.0 else 'score-medium' if score >= 7.0 else 'score-low'
            html_content += f"""
            <li class="article-item">
                <div class="article-title">
                    <a href="{article.get('url', '#')}" target="_blank">{article.get('title', 'N/A')}</a>
                </div>
                <div class="article-meta">
                    <span><strong>Source:</strong> {article.get('source', 'N/A')}</span>
                    <span><strong>Score:</strong> <span class="score-badge {score_class}">{score:.2f}</span></span>
                    <span><strong>Published:</strong> {article.get('date_published', 'N/A')}</span>
                </div>
            </li>
"""
        
        html_content += f"""
        </ul>
        
        <div class="footer">
            <p>Report generated at {report_data.get('generated_at', 'Unknown')} UTC</p>
            <p>AI News WebCrawler - Automated Scraping System</p>
        </div>
    </div>
</body>
</html>
"""
        
        # Ensure output directory exists
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write HTML file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        logger.info(f"HTML report saved: {output_path}")
        return True
        
    except Exception as e:
        logger.error(f"Error creating HTML report: {e}", exc_info=True)
        return False


def get_scraping_stats(log_path: Path) -> Dict[str, Any]:
    """
    Parse logs for success rate, errors, and timing information.
    
    Args:
        log_path: Path to the log file
        
    Returns:
        Dictionary containing:
        {
            'total_scrapes': count,
            'successful_scrapes': count,
            'failed_scrapes': count,
            'success_rate': percentage,
            'total_articles': count,
            'errors': list of error messages,
            'average_time': seconds,
            'last_scrape': timestamp
        }
    """
    try:
        if not log_path.exists():
            logger.warning(f"Log file not found: {log_path}")
            return {
                'total_scrapes': 0,
                'successful_scrapes': 0,
                'failed_scrapes': 0,
                'success_rate': 0.0,
                'total_articles': 0,
                'errors': [],
                'average_time': 0.0,
                'last_scrape': None
            }
        
        stats = {
            'total_scrapes': 0,
            'successful_scrapes': 0,
            'failed_scrapes': 0,
            'total_articles': 0,
            'errors': [],
            'scrape_times': [],
            'last_scrape': None
        }
        
        # Patterns for parsing logs
        scrape_start_pattern = re.compile(r'Starting Tier (\d+) scraping')
        scrape_success_pattern = re.compile(r'Tier (\d+) scraping completed.*?(\d+)/(\d+) successful.*?(\d+) articles saved')
        scrape_error_pattern = re.compile(r'Error (?:scraping|in Tier) (\d+).*?:(.*)')
        article_count_pattern = re.compile(r'Successfully scraped.*?: (\d+) new articles')
        
        with open(log_path, 'r', encoding='utf-8') as f:
            for line in f:
                # Check for scrape start
                if scrape_start_pattern.search(line):
                    stats['total_scrapes'] += 1
                
                # Check for successful scrape
                success_match = scrape_success_pattern.search(line)
                if success_match:
                    stats['successful_scrapes'] += 1
                    articles_saved = int(success_match.group(4))
                    stats['total_articles'] += articles_saved
                
                # Check for errors
                error_match = scrape_error_pattern.search(line)
                if error_match:
                    stats['failed_scrapes'] += 1
                    error_msg = error_match.group(2).strip()
                    if error_msg and error_msg not in stats['errors']:
                        stats['errors'].append(error_msg[:200])  # Limit error message length
                
                # Extract article count from individual scrapes
                article_match = article_count_pattern.search(line)
                if article_match:
                    articles = int(article_match.group(1))
                    stats['total_articles'] += articles
                
                # Track last scrape time (look for timestamps)
                timestamp_match = re.search(r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})', line)
                if timestamp_match and 'scraping' in line.lower():
                    stats['last_scrape'] = timestamp_match.group(1)
        
        # Calculate success rate
        if stats['total_scrapes'] > 0:
            stats['success_rate'] = (stats['successful_scrapes'] / stats['total_scrapes']) * 100
        else:
            stats['success_rate'] = 0.0
        
        # Limit errors list
        stats['errors'] = stats['errors'][:20]  # Keep last 20 unique errors
        
        logger.info(f"Parsed scraping stats: {stats['total_scrapes']} scrapes, {stats['success_rate']:.1f}% success rate")
        return stats
        
    except Exception as e:
        logger.error(f"Error parsing scraping stats: {e}", exc_info=True)
        return {
            'total_scrapes': 0,
            'successful_scrapes': 0,
            'failed_scrapes': 0,
            'success_rate': 0.0,
            'total_articles': 0,
            'errors': [],
            'average_time': 0.0,
            'last_scrape': None
        }

