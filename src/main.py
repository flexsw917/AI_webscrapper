"""
Main application entry point with CLI interface for AI News WebCrawler.

This module provides command-line interface for:
- Manual scraping (by tier or specific source)
- Automated scheduling
- Test mode (scrape without saving to DB)
- Report generation
- Source listing
"""

import argparse
import logging
import sys
from datetime import datetime, date, timezone
from pathlib import Path
from typing import Dict, List, Optional, Any

# Try to import rich for nice CLI output (optional)
try:
    from rich.console import Console
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TimeElapsedColumn
    from rich.table import Table
    from rich.panel import Panel
    from rich import box
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

from config import (
    DATABASE_PATH,
    LOG_FILE,
    LOG_LEVEL,
    LOGS_DIR,
    OUTPUT_DIR
)
from src.config.sources import (
    TIER_1_SOURCES,
    TIER_2_SOURCES,
    TIER_3_SOURCES,
    SOURCES_BY_NAME,
    SOURCES_BY_PRIORITY,
    ALL_SOURCES
)
from src.scrapers import (
    TechCrunchScraper,
    VentureBeatScraper,
    VergeScraper,
    AINewsScraper,
    HackerNewsScraper
)
from src.utils.storage import init_database, insert_article, check_duplicate
from src.utils.scheduler import ScraperScheduler
from src.utils.reporter import generate_daily_report
from src.utils.filters import calculate_video_score

# Initialize console for rich output (if available)
console = Console() if RICH_AVAILABLE else None

# Mapping of source names to scraper classes (same as in scheduler)
SCRAPER_CLASSES = {
    "TechCrunch": TechCrunchScraper,
    "VentureBeat AI": VentureBeatScraper,
    "The Verge": VergeScraper,
    "AI News": AINewsScraper,
    "Hacker News": HackerNewsScraper,
}

# Initialize logger (will be configured in setup_logging)
logger = logging.getLogger(__name__)


def setup_logging(verbose: bool = False, log_file: Optional[Path] = None) -> None:
    """
    Configure logging for file and console output.
    
    Args:
        verbose: If True, set log level to DEBUG, otherwise use INFO
        log_file: Path to log file. If None, uses default from config
    """
    # Determine log level
    level = logging.DEBUG if verbose else logging.INFO
    
    # Get log file path
    if log_file is None:
        log_file = LOG_FILE
    
    # Ensure log directory exists
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    # Create formatters
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    console_formatter = logging.Formatter(
        '%(levelname)s - %(message)s'
    )
    
    # File handler
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(level)
    file_handler.setFormatter(file_formatter)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(console_formatter)
    
    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(level)
    root_logger.addHandler(file_handler)
    root_logger.addHandler(console_handler)
    
    logger.info(f"Logging configured (level: {logging.getLevelName(level)}, file: {log_file})")


def get_scraper_instance(source_name: str):
    """
    Get scraper instance for a source name.
    
    Args:
        source_name: Name of the source
        
    Returns:
        Scraper instance or None if not found
    """
    scraper_class = SCRAPER_CLASSES.get(source_name)
    if scraper_class:
        try:
            return scraper_class()
        except Exception as e:
            logger.error(f"Failed to instantiate scraper for {source_name}: {e}")
            return None
    
    logger.warning(f"No scraper class found for source: {source_name}")
    return None


def scrape_tier(tier_number: int, test_mode: bool = False) -> Dict[str, Any]:
    """
    Scrape all sources in a specific tier.
    
    Args:
        tier_number: Tier number (1, 2, or 3)
        test_mode: If True, don't save to database
        
    Returns:
        Dictionary with scraping results
    """
    # Validate tier number
    if tier_number not in [1, 2, 3]:
        raise ValueError(f"Invalid tier number: {tier_number}. Must be 1, 2, or 3")
    
    # Get sources for tier
    sources_list = SOURCES_BY_PRIORITY.get(tier_number, [])
    if not sources_list:
        logger.warning(f"No sources configured for Tier {tier_number}")
        return {
            'tier': tier_number,
            'total_sources': 0,
            'successful': 0,
            'failed': 0,
            'total_articles': 0,
            'new_articles': 0,
            'duplicates': 0,
            'errors': []
        }
    
    logger.info(f"Starting Tier {tier_number} scraping ({len(sources_list)} sources, test_mode={test_mode})")
    
    # Initialize database if not in test mode
    if not test_mode:
        init_database(DATABASE_PATH)
    
    results = {
        'tier': tier_number,
        'total_sources': len(sources_list),
        'successful': 0,
        'failed': 0,
        'total_articles': 0,
        'new_articles': 0,
        'duplicates': 0,
        'errors': [],
        'start_time': datetime.now(timezone.utc).isoformat()
    }
    
    # Display progress if rich is available
    if RICH_AVAILABLE:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TimeElapsedColumn(),
            console=console
        ) as progress:
            task = progress.add_task(f"Scraping Tier {tier_number}...", total=len(sources_list))
            
            for source in sources_list:
                source_name = source.get('name', 'Unknown')
                progress.update(task, description=f"Scraping {source_name}...")
                
                source_result = scrape_source(source_name, test_mode=test_mode, show_progress=False)
                
                results['successful'] += 1 if source_result['success'] else 0
                results['failed'] += 1 if not source_result['success'] else 0
                results['total_articles'] += source_result['total_articles']
                results['new_articles'] += source_result['new_articles']
                results['duplicates'] += source_result['duplicates']
                
                if source_result['error']:
                    results['errors'].append(f"{source_name}: {source_result['error']}")
                
                progress.advance(task)
    else:
        # Fallback progress display
        for idx, source in enumerate(sources_list, 1):
            source_name = source.get('name', 'Unknown')
            print(f"[{idx}/{len(sources_list)}] Scraping {source_name}...")
            
            source_result = scrape_source(source_name, test_mode=test_mode, show_progress=False)
            
            results['successful'] += 1 if source_result['success'] else 0
            results['failed'] += 1 if not source_result['success'] else 0
            results['total_articles'] += source_result['total_articles']
            results['new_articles'] += source_result['new_articles']
            results['duplicates'] += source_result['duplicates']
            
            if source_result['error']:
                results['errors'].append(f"{source_name}: {source_result['error']}")
    
    results['end_time'] = datetime.now(timezone.utc).isoformat()
    
    # Display summary
    display_scrape_summary(results, tier=f"Tier {tier_number}")
    
    return results


def scrape_source(source_name: str, test_mode: bool = False, show_progress: bool = True) -> Dict[str, Any]:
    """
    Scrape a specific source.
    
    Args:
        source_name: Name of the source to scrape
        test_mode: If True, don't save to database
        show_progress: If True, display progress indicators
        
    Returns:
        Dictionary with scraping results
    """
    # Validate source name
    source_config = SOURCES_BY_NAME.get(source_name)
    if not source_config:
        error_msg = f"Source '{source_name}' not found. Use --list-sources to see available sources."
        logger.error(error_msg)
        return {
            'success': False,
            'source': source_name,
            'total_articles': 0,
            'new_articles': 0,
            'duplicates': 0,
            'error': error_msg
        }
    
    logger.info(f"Scraping {source_name} (test_mode={test_mode})")
    
    # Initialize database if not in test mode
    if not test_mode:
        init_database(DATABASE_PATH)
    
    # Get scraper instance
    scraper = get_scraper_instance(source_name)
    if not scraper:
        error_msg = f"No scraper available for {source_name}"
        logger.error(error_msg)
        return {
            'success': False,
            'source': source_name,
            'total_articles': 0,
            'new_articles': 0,
            'duplicates': 0,
            'error': error_msg
        }
    
    try:
        # Determine scrape URL
        scrape_url = getattr(scraper, 'scrape_url', None) or source_config.get('base_url', '')
        
        if show_progress and RICH_AVAILABLE:
            console.print(f"[cyan]Fetching[/cyan] {source_name}...")
        
        # Fetch and parse page
        html = scraper.get_page(scrape_url)
        if not html:
            error_msg = f"Failed to fetch page for {source_name}"
            logger.error(error_msg)
            return {
                'success': False,
                'source': source_name,
                'total_articles': 0,
                'new_articles': 0,
                'duplicates': 0,
                'error': error_msg
            }
        
        if show_progress and RICH_AVAILABLE:
            console.print(f"[cyan]Parsing[/cyan] HTML...")
        
        # Parse HTML
        soup = scraper.parse_html(html)
        if not soup:
            error_msg = f"Failed to parse HTML for {source_name}"
            logger.error(error_msg)
            return {
                'success': False,
                'source': source_name,
                'total_articles': 0,
                'new_articles': 0,
                'duplicates': 0,
                'error': error_msg
            }
        
        if show_progress and RICH_AVAILABLE:
            console.print(f"[cyan]Extracting[/cyan] articles...")
        
        # Extract articles
        articles = scraper.extract_articles(soup)
        if not articles:
            logger.warning(f"No articles extracted from {source_name}")
            return {
                'success': True,
                'source': source_name,
                'total_articles': 0,
                'new_articles': 0,
                'duplicates': 0,
                'error': None
            }
        
        logger.info(f"Extracted {len(articles)} articles from {source_name}")
        
        # Process and save articles
        new_count = 0
        duplicate_count = 0
        
        if show_progress and RICH_AVAILABLE:
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                BarColumn(),
                console=console
            ) as progress:
                task = progress.add_task("Processing articles...", total=len(articles))
                
                for article in articles:
                    article['source'] = source_name
                    article['date_scraped'] = datetime.now(timezone.utc).isoformat()
                    
                    # Calculate video score
                    score = calculate_video_score(article)
                    article['score'] = score
                    
                    # Save to database (if not in test mode)
                    if not test_mode:
                        if insert_article(DATABASE_PATH, article):
                            new_count += 1
                        else:
                            duplicate_count += 1
                    else:
                        # In test mode, just check for duplicates
                        if check_duplicate(DATABASE_PATH, article['url'], article.get('title', '')):
                            duplicate_count += 1
                        else:
                            new_count += 1
                    
                    progress.advance(task)
        else:
            for article in articles:
                article['source'] = source_name
                article['date_scraped'] = datetime.now(timezone.utc).isoformat()
                
                # Calculate video score
                score = calculate_video_score(article)
                article['score'] = score
                
                # Save to database (if not in test mode)
                if not test_mode:
                    if insert_article(DATABASE_PATH, article):
                        new_count += 1
                    else:
                        duplicate_count += 1
                else:
                    # In test mode, just check for duplicates
                    if check_duplicate(DATABASE_PATH, article['url'], article.get('title', '')):
                        duplicate_count += 1
                    else:
                        new_count += 1
        
        logger.info(
            f"Successfully scraped {source_name}: "
            f"{new_count} new articles, {duplicate_count} duplicates"
        )
        
        return {
            'success': True,
            'source': source_name,
            'total_articles': len(articles),
            'new_articles': new_count,
            'duplicates': duplicate_count,
            'error': None
        }
        
    except Exception as e:
        error_msg = f"Error scraping {source_name}: {str(e)}"
        logger.error(error_msg, exc_info=True)
        return {
            'success': False,
            'source': source_name,
            'total_articles': 0,
            'new_articles': 0,
            'duplicates': 0,
            'error': error_msg
        }


def start_automated_scraping() -> None:
    """
    Start automated scheduling for scraping.
    
    This will run continuously until interrupted (Ctrl+C).
    """
    logger.info("Starting automated scraping scheduler...")
    
    # Initialize database
    init_database(DATABASE_PATH)
    
    # Create scheduler
    scheduler = ScraperScheduler(db_path=DATABASE_PATH, output_dir=OUTPUT_DIR)
    
    # Start scheduler
    scheduler.start()
    
    if RICH_AVAILABLE:
        console.print(Panel(
            "[green]Automated scraping scheduler started![/green]\n\n"
            "The scheduler will run in the background and scrape sources at scheduled times:\n"
            "- Tier 1: Every 6 hours (0:00, 6:00, 12:00, 18:00 UTC)\n"
            "- Tier 2: Every 12 hours (8:00, 20:00 UTC)\n"
            "- Tier 3: Twice daily (9:00, 17:00 UTC)\n"
            "- Daily Report: Daily (22:00 UTC)\n\n"
            "Press Ctrl+C to stop.",
            title="Scheduler Running",
            border_style="green"
        ))
    else:
        print("\n" + "="*60)
        print("Automated scraping scheduler started!")
        print("="*60)
        print("\nThe scheduler will run in the background.")
        print("Press Ctrl+C to stop.\n")
    
    try:
        # Keep running until interrupted
        while True:
            import time
            time.sleep(60)  # Check every minute
    except KeyboardInterrupt:
        logger.info("Stopping scheduler...")
        scheduler.stop()
        
        if RICH_AVAILABLE:
            console.print("\n[yellow]Scheduler stopped.[/yellow]")
        else:
            print("\nScheduler stopped.")


def generate_report(report_date: Optional[str] = None) -> None:
    """
    Generate a daily report for a specific date.
    
    Args:
        report_date: Date in YYYY-MM-DD format. If None, uses today's date.
    """
    try:
        # Parse date
        if report_date:
            try:
                report_date_obj = datetime.strptime(report_date, "%Y-%m-%d").date()
            except ValueError:
                error_msg = f"Invalid date format: {report_date}. Use YYYY-MM-DD format."
                logger.error(error_msg)
                if RICH_AVAILABLE:
                    console.print(f"[red]Error:[/red] {error_msg}")
                else:
                    print(f"Error: {error_msg}")
                return
        else:
            report_date_obj = datetime.now(timezone.utc).date()
        
        logger.info(f"Generating report for {report_date_obj}")
        
        if RICH_AVAILABLE:
            console.print(f"[cyan]Generating report for {report_date_obj}...[/cyan]")
        else:
            print(f"Generating report for {report_date_obj}...")
        
        # Generate report
        report_path = generate_daily_report(DATABASE_PATH, report_date_obj)
        
        if report_path:
            if RICH_AVAILABLE:
                console.print(f"[green]Report generated successfully![/green]")
                console.print(f"Report saved to: [cyan]{report_path}[/cyan]")
            else:
                print(f"\nReport generated successfully!")
                print(f"Report saved to: {report_path}")
        else:
            if RICH_AVAILABLE:
                console.print(f"[yellow]No articles found for {report_date_obj}. Report not generated.[/yellow]")
            else:
                print(f"No articles found for {report_date_obj}. Report not generated.")
    
    except Exception as e:
        error_msg = f"Error generating report: {str(e)}"
        logger.error(error_msg, exc_info=True)
        if RICH_AVAILABLE:
            console.print(f"[red]Error:[/red] {error_msg}")
        else:
            print(f"Error: {error_msg}")


def list_sources() -> None:
    """
    Display all configured sources organized by tier.
    """
    if RICH_AVAILABLE:
        # Create table for each tier
        for tier_num in [1, 2, 3]:
            sources = SOURCES_BY_PRIORITY.get(tier_num, [])
            if not sources:
                continue
            
            table = Table(title=f"Tier {tier_num} Sources", box=box.ROUNDED)
            table.add_column("Name", style="cyan", no_wrap=True)
            table.add_column("Type", style="magenta")
            table.add_column("Base URL", style="green")
            table.add_column("Scraper Available", style="yellow", justify="center")
            
            for source in sources:
                source_name = source.get('name', 'Unknown')
                source_type = source.get('type', 'unknown')
                base_url = source.get('base_url', 'N/A')
                has_scraper = "✓" if source_name in SCRAPER_CLASSES else "✗"
                
                table.add_row(source_name, source_type, base_url, has_scraper)
            
            console.print(table)
            console.print()  # Empty line between tables
        
        # Summary
        total_sources = len(ALL_SOURCES)
        scrapers_available = len([s for s in ALL_SOURCES if s['name'] in SCRAPER_CLASSES])
        
        console.print(Panel(
            f"Total Sources: {total_sources}\n"
            f"Scrapers Available: {scrapers_available}",
            title="Summary",
            border_style="blue"
        ))
    else:
        # Fallback text output
        print("\n" + "="*60)
        print("CONFIGURED SOURCES")
        print("="*60)
        
        for tier_num in [1, 2, 3]:
            sources = SOURCES_BY_PRIORITY.get(tier_num, [])
            if not sources:
                continue
            
            print(f"\nTier {tier_num} Sources:")
            print("-" * 60)
            
            for source in sources:
                source_name = source.get('name', 'Unknown')
                source_type = source.get('type', 'unknown')
                base_url = source.get('base_url', 'N/A')
                has_scraper = "Yes" if source_name in SCRAPER_CLASSES else "No"
                
                print(f"  Name: {source_name}")
                print(f"    Type: {source_type}")
                print(f"    URL: {base_url}")
                print(f"    Scraper: {has_scraper}")
                print()
        
        total_sources = len(ALL_SOURCES)
        scrapers_available = len([s for s in ALL_SOURCES if s['name'] in SCRAPER_CLASSES])
        print(f"Total Sources: {total_sources}")
        print(f"Scrapers Available: {scrapers_available}")


def display_scrape_summary(results: Dict[str, Any], tier: Optional[str] = None) -> None:
    """
    Display a summary of scraping results.
    
    Args:
        results: Dictionary with scraping results
        tier: Optional tier identifier for display
    """
    if RICH_AVAILABLE:
        title = f"Scraping Summary - {tier}" if tier else "Scraping Summary"
        
        summary_text = (
            f"Sources: {results.get('total_sources', 0)}\n"
            f"Successful: {results.get('successful', 0)}\n"
            f"Failed: {results.get('failed', 0)}\n"
            f"Total Articles: {results.get('total_articles', 0)}\n"
            f"New Articles: {results.get('new_articles', 0)}\n"
            f"Duplicates: {results.get('duplicates', 0)}"
        )
        
        if results.get('errors'):
            summary_text += f"\n\nErrors: {len(results['errors'])}"
        
        border_color = "green" if results.get('failed', 0) == 0 else "yellow"
        
        console.print(Panel(
            summary_text,
            title=title,
            border_style=border_color
        ))
        
        if results.get('errors'):
            console.print("\n[red]Errors:[/red]")
            for error in results['errors'][:5]:  # Show first 5 errors
                console.print(f"  • {error}")
            if len(results['errors']) > 5:
                console.print(f"  ... and {len(results['errors']) - 5} more")
    else:
        # Fallback text output
        print("\n" + "="*60)
        if tier:
            print(f"SCRAPING SUMMARY - {tier}")
        else:
            print("SCRAPING SUMMARY")
        print("="*60)
        print(f"Sources: {results.get('total_sources', 0)}")
        print(f"Successful: {results.get('successful', 0)}")
        print(f"Failed: {results.get('failed', 0)}")
        print(f"Total Articles: {results.get('total_articles', 0)}")
        print(f"New Articles: {results.get('new_articles', 0)}")
        print(f"Duplicates: {results.get('duplicates', 0)}")
        
        if results.get('errors'):
            print(f"\nErrors ({len(results['errors'])}):")
            for error in results['errors'][:5]:
                print(f"  • {error}")
            if len(results['errors']) > 5:
                print(f"  ... and {len(results['errors']) - 5} more")
        print("="*60 + "\n")


def main() -> None:
    """
    Main entry point for the CLI application.
    
    Parses command-line arguments and routes to appropriate functions.
    """
    parser = argparse.ArgumentParser(
        description="AI News WebCrawler - Command-line interface",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py --manual --tier 1
  python main.py --manual --source techcrunch
  python main.py --auto
  python main.py --test --tier 1
  python main.py --report --date 2024-11-28
  python main.py --list-sources
        """
    )
    
    # Main command groups (mutually exclusive)
    command_group = parser.add_mutually_exclusive_group(required=True)
    command_group.add_argument(
        '--manual',
        action='store_true',
        help='Manually scrape sources'
    )
    command_group.add_argument(
        '--auto',
        action='store_true',
        help='Start automated scheduling'
    )
    command_group.add_argument(
        '--test',
        action='store_true',
        help='Test mode (scrape but don\'t save to DB)'
    )
    command_group.add_argument(
        '--report',
        action='store_true',
        help='Generate daily report'
    )
    command_group.add_argument(
        '--list-sources',
        action='store_true',
        help='Display all configured sources'
    )
    
    # Options for manual/test scraping
    parser.add_argument(
        '--tier',
        type=int,
        choices=[1, 2, 3],
        help='Tier number to scrape (1, 2, or 3)'
    )
    parser.add_argument(
        '--source',
        type=str,
        help='Specific source name to scrape (case-sensitive)'
    )
    
    # Report options
    parser.add_argument(
        '--date',
        type=str,
        help='Date for report generation (YYYY-MM-DD format)'
    )
    
    # General options
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging (DEBUG level)'
    )
    
    # Parse arguments
    args = parser.parse_args()
    
    # Setup logging
    setup_logging(verbose=args.verbose)
    
    # Validate arguments
    if args.manual or args.test:
        if not args.tier and not args.source:
            parser.error("--manual or --test requires either --tier or --source")
        if args.tier and args.source:
            parser.error("Cannot specify both --tier and --source")
    
    if args.report and args.date:
        # Validate date format
        try:
            datetime.strptime(args.date, "%Y-%m-%d")
        except ValueError:
            parser.error(f"Invalid date format: {args.date}. Use YYYY-MM-DD format.")
    
    # Route to appropriate function
    try:
        if args.list_sources:
            list_sources()
        
        elif args.report:
            generate_report(args.date)
        
        elif args.auto:
            start_automated_scraping()
        
        elif args.manual:
            if args.tier:
                scrape_tier(args.tier, test_mode=False)
            elif args.source:
                # Normalize source name (case-insensitive lookup)
                source_name = None
                for name in SOURCES_BY_NAME.keys():
                    if name.lower() == args.source.lower():
                        source_name = name
                        break
                
                if not source_name:
                    logger.error(f"Source '{args.source}' not found. Use --list-sources to see available sources.")
                    if RICH_AVAILABLE:
                        console.print(f"[red]Error:[/red] Source '{args.source}' not found.")
                    else:
                        print(f"Error: Source '{args.source}' not found.")
                    sys.exit(1)
                
                result = scrape_source(source_name, test_mode=False)
                display_scrape_summary({
                    'total_sources': 1,
                    'successful': 1 if result['success'] else 0,
                    'failed': 0 if result['success'] else 1,
                    'total_articles': result['total_articles'],
                    'new_articles': result['new_articles'],
                    'duplicates': result['duplicates'],
                    'errors': [result['error']] if result['error'] else []
                }, tier=source_name)
        
        elif args.test:
            if args.tier:
                scrape_tier(args.tier, test_mode=True)
            elif args.source:
                # Normalize source name (case-insensitive lookup)
                source_name = None
                for name in SOURCES_BY_NAME.keys():
                    if name.lower() == args.source.lower():
                        source_name = name
                        break
                
                if not source_name:
                    logger.error(f"Source '{args.source}' not found. Use --list-sources to see available sources.")
                    if RICH_AVAILABLE:
                        console.print(f"[red]Error:[/red] Source '{args.source}' not found.")
                    else:
                        print(f"Error: Source '{args.source}' not found.")
                    sys.exit(1)
                
                result = scrape_source(source_name, test_mode=True)
                display_scrape_summary({
                    'total_sources': 1,
                    'successful': 1 if result['success'] else 0,
                    'failed': 0 if result['success'] else 1,
                    'total_articles': result['total_articles'],
                    'new_articles': result['new_articles'],
                    'duplicates': result['duplicates'],
                    'errors': [result['error']] if result['error'] else []
                }, tier=f"{source_name} (TEST MODE)")
    
    except KeyboardInterrupt:
        logger.info("Interrupted by user")
        if RICH_AVAILABLE:
            console.print("\n[yellow]Interrupted by user[/yellow]")
        else:
            print("\nInterrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Unexpected error: {e}", exc_info=True)
        if RICH_AVAILABLE:
            console.print(f"[red]Error:[/red] {str(e)}")
        else:
            print(f"Error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()

