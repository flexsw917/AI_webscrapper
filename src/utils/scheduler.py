"""
Scheduler and automation system for AI News WebCrawler.

This module provides automated scheduling for scraping different source tiers
at specified intervals, with comprehensive error handling and logging.
"""

import logging
import threading
import time
from datetime import datetime, timezone
from typing import Dict, List, Optional, Any
from pathlib import Path

import schedule

from config import DATABASE_PATH, OUTPUT_DIR
from src.config.sources import (
    TIER_1_SOURCES,
    TIER_2_SOURCES,
    TIER_3_SOURCES,
    SOURCES_BY_NAME
)
from src.scrapers import (
    TechCrunchScraper,
    VentureBeatScraper,
    VergeScraper,
    AINewsScraper,
    HackerNewsScraper
)
from src.utils.storage import init_database, insert_article
from src.utils.filters import calculate_video_score, rank_articles

# Initialize logger
logger = logging.getLogger(__name__)


# Mapping of source names to scraper classes
SCRAPER_CLASSES = {
    "TechCrunch": TechCrunchScraper,
    "VentureBeat AI": VentureBeatScraper,
    "The Verge": VergeScraper,
    "AI News": AINewsScraper,
    "Hacker News": HackerNewsScraper,
}


class ScraperScheduler:
    """
    Scheduler for automated scraping at different intervals.
    
    Manages scheduled scraping tasks for different source tiers:
    - Tier 1: Every 6 hours (0:00, 6:00, 12:00, 18:00 UTC)
    - Tier 2: Every 12 hours (8:00, 20:00 UTC)
    - Tier 3: Twice daily (9:00, 17:00 UTC)
    - Tier 4: Daily (10:00 UTC)
    - Daily Report: Daily (22:00 UTC)
    
    Note: The schedule library uses system local time. For UTC scheduling,
    ensure the system timezone is set to UTC, or adjust the times accordingly.
    
    Features:
    - Prevents overlapping scrapes
    - Comprehensive error handling
    - Manual trigger capability
    - Graceful shutdown
    - Runs in separate thread to avoid blocking
    """
    
    def __init__(self, db_path: Optional[Path] = None, output_dir: Optional[Path] = None):
        """
        Initialize the scraper scheduler.
        
        Args:
            db_path: Path to SQLite database. If None, uses default from config.
            output_dir: Directory for output files. If None, uses default from config.
        """
        self.db_path = Path(db_path) if db_path else DATABASE_PATH
        self.output_dir = Path(output_dir) if output_dir else OUTPUT_DIR
        
        # Ensure directories exist
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Initialize database
        init_database(self.db_path)
        
        # Threading control
        self.running = False
        self.scheduler_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._active_scrapes: Dict[str, bool] = {}
        
        # Track scheduled jobs
        self.scheduled_jobs = []
        
        logger.info(f"Scheduler initialized (DB: {self.db_path}, Output: {self.output_dir})")
    
    def _get_scraper_instance(self, source_name: str):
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
    
    def _is_scrape_running(self, source_name: str) -> bool:
        """
        Check if a scrape is currently running for a source.
        
        Args:
            source_name: Name of the source
            
        Returns:
            True if scrape is running, False otherwise
        """
        with self._lock:
            return self._active_scrapes.get(source_name, False)
    
    def _mark_scrape_start(self, source_name: str):
        """Mark a scrape as started."""
        with self._lock:
            self._active_scrapes[source_name] = True
    
    def _mark_scrape_end(self, source_name: str):
        """Mark a scrape as finished."""
        with self._lock:
            self._active_scrapes[source_name] = False
    
    def run_scraper(self, tier: int, sources_list: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Execute scraping for a specific tier.
        
        Args:
            tier: Tier number (1, 2, 3, or 4)
            sources_list: List of source dictionaries to scrape
            
        Returns:
            Dictionary with scraping results:
            {
                'tier': tier,
                'total_sources': len(sources_list),
                'successful': count,
                'failed': count,
                'total_articles': count,
                'errors': list of error messages
            }
        """
        logger.info(f"Starting Tier {tier} scraping ({len(sources_list)} sources)")
        
        results = {
            'tier': tier,
            'total_sources': len(sources_list),
            'successful': 0,
            'failed': 0,
            'total_articles': 0,
            'errors': [],
            'start_time': datetime.now(timezone.utc).isoformat()
        }
        
        for source in sources_list:
            source_name = source.get('name', 'Unknown')
            
            # Check if scrape is already running
            if self._is_scrape_running(source_name):
                logger.warning(f"Skipping {source_name} - scrape already in progress")
                results['errors'].append(f"{source_name}: Scrape already in progress")
                continue
            
            # Mark scrape as started
            self._mark_scrape_start(source_name)
            
            try:
                # Get scraper instance
                scraper = self._get_scraper_instance(source_name)
                if not scraper:
                    results['failed'] += 1
                    results['errors'].append(f"{source_name}: No scraper available")
                    self._mark_scrape_end(source_name)
                    continue
                
                # Determine scrape URL
                scrape_url = getattr(scraper, 'scrape_url', None) or source.get('base_url', '')
                
                logger.info(f"Scraping {source_name} from {scrape_url}")
                
                # Fetch and parse page
                html = scraper.get_page(scrape_url)
                if not html:
                    logger.warning(f"Failed to fetch page for {source_name}")
                    results['failed'] += 1
                    results['errors'].append(f"{source_name}: Failed to fetch page")
                    self._mark_scrape_end(source_name)
                    continue
                
                # Parse HTML
                soup = scraper.parse_html(html)
                if not soup:
                    logger.warning(f"Failed to parse HTML for {source_name}")
                    results['failed'] += 1
                    results['errors'].append(f"{source_name}: Failed to parse HTML")
                    self._mark_scrape_end(source_name)
                    continue
                
                # Extract articles
                articles = scraper.extract_articles(soup)
                if not articles:
                    logger.warning(f"No articles extracted from {source_name}")
                    results['successful'] += 1  # Still counts as successful
                    self._mark_scrape_end(source_name)
                    continue
                
                logger.info(f"Extracted {len(articles)} articles from {source_name}")
                
                # Process and save articles
                saved_count = 0
                for article in articles:
                    try:
                        # Add source information
                        article['source'] = source_name
                        article['date_scraped'] = datetime.now(timezone.utc).isoformat()
                        
                        # Calculate video score
                        score = calculate_video_score(article)
                        article['score'] = score
                        
                        # Save to database
                        if insert_article(self.db_path, article):
                            saved_count += 1
                    
                    except Exception as e:
                        logger.error(f"Error processing article from {source_name}: {e}")
                        continue
                
                results['successful'] += 1
                results['total_articles'] += saved_count
                logger.info(f"Successfully scraped {source_name}: {saved_count} new articles")
                
            except Exception as e:
                logger.error(f"Error scraping {source_name}: {e}", exc_info=True)
                results['failed'] += 1
                results['errors'].append(f"{source_name}: {str(e)}")
            
            finally:
                # Always mark scrape as ended
                self._mark_scrape_end(source_name)
        
        results['end_time'] = datetime.now(timezone.utc).isoformat()
        logger.info(
            f"Tier {tier} scraping completed: "
            f"{results['successful']}/{results['total_sources']} successful, "
            f"{results['total_articles']} articles saved"
        )
        
        return results
    
    def schedule_tier_1(self):
        """Schedule Tier 1 sources to run every 6 hours (0:00, 6:00, 12:00, 18:00 UTC)."""
        schedule.every().day.at("00:00").do(
            self._run_tier_job, 1, TIER_1_SOURCES
        ).tag("tier_1")
        schedule.every().day.at("06:00").do(
            self._run_tier_job, 1, TIER_1_SOURCES
        ).tag("tier_1")
        schedule.every().day.at("12:00").do(
            self._run_tier_job, 1, TIER_1_SOURCES
        ).tag("tier_1")
        schedule.every().day.at("18:00").do(
            self._run_tier_job, 1, TIER_1_SOURCES
        ).tag("tier_1")
        
        logger.info("Scheduled Tier 1 sources (every 6 hours: 0:00, 6:00, 12:00, 18:00 UTC)")
    
    def schedule_tier_2(self):
        """Schedule Tier 2 sources to run every 12 hours (8:00, 20:00 UTC)."""
        schedule.every().day.at("08:00").do(
            self._run_tier_job, 2, TIER_2_SOURCES
        ).tag("tier_2")
        schedule.every().day.at("20:00").do(
            self._run_tier_job, 2, TIER_2_SOURCES
        ).tag("tier_2")
        
        logger.info("Scheduled Tier 2 sources (every 12 hours: 8:00, 20:00 UTC)")
    
    def schedule_tier_3(self):
        """Schedule Tier 3 sources to run twice daily (9:00, 17:00 UTC)."""
        schedule.every().day.at("09:00").do(
            self._run_tier_job, 3, TIER_3_SOURCES
        ).tag("tier_3")
        schedule.every().day.at("17:00").do(
            self._run_tier_job, 3, TIER_3_SOURCES
        ).tag("tier_3")
        
        logger.info("Scheduled Tier 3 sources (twice daily: 9:00, 17:00 UTC)")
    
    def schedule_tier_4(self):
        """Schedule Tier 4 sources to run daily (10:00 UTC)."""
        # Note: Tier 4 sources are not defined in sources.py, but method is included
        # for future expansion or manual configuration
        schedule.every().day.at("10:00").do(
            self._run_tier_job, 4, []
        ).tag("tier_4")
        
        logger.info("Scheduled Tier 4 sources (daily: 10:00 UTC)")
    
    def schedule_daily_report(self):
        """Schedule daily report generation (22:00 UTC)."""
        schedule.every().day.at("22:00").do(
            self._run_daily_report_job
        ).tag("daily_report")
        
        logger.info("Scheduled daily report (22:00 UTC)")
    
    def _run_tier_job(self, tier: int, sources_list: List[Dict[str, Any]]):
        """Wrapper for tier job execution with error handling."""
        try:
            self.run_scraper(tier, sources_list)
        except Exception as e:
            logger.error(f"Error in Tier {tier} job: {e}", exc_info=True)
    
    def _run_daily_report_job(self):
        """Wrapper for daily report job execution."""
        try:
            from src.utils.reporter import generate_daily_report
            date = datetime.now(timezone.utc).date()
            report_path = generate_daily_report(self.db_path, date)
            if report_path:
                logger.info(f"Daily report generated: {report_path}")
        except Exception as e:
            logger.error(f"Error generating daily report: {e}", exc_info=True)
    
    def start(self):
        """
        Begin scheduled execution in a separate thread.
        
        This method starts the scheduler in a background thread to avoid
        blocking the main thread. The scheduler will run continuously
        until stop() is called.
        """
        if self.running:
            logger.warning("Scheduler is already running")
            return
        
        # Schedule all tiers
        self.schedule_tier_1()
        self.schedule_tier_2()
        self.schedule_tier_3()
        self.schedule_tier_4()
        self.schedule_daily_report()
        
        self.running = True
        
        def run_scheduler():
            """Run the scheduler loop in a separate thread."""
            logger.info("Scheduler thread started")
            while self.running:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
            logger.info("Scheduler thread stopped")
        
        self.scheduler_thread = threading.Thread(target=run_scheduler, daemon=True)
        self.scheduler_thread.start()
        
        logger.info("Scheduler started successfully")
    
    def stop(self):
        """
        Graceful shutdown of the scheduler.
        
        Waits for any running scrapes to complete before stopping.
        """
        if not self.running:
            logger.warning("Scheduler is not running")
            return
        
        logger.info("Stopping scheduler...")
        self.running = False
        
        # Clear all scheduled jobs
        schedule.clear()
        
        # Wait for scheduler thread to finish
        if self.scheduler_thread and self.scheduler_thread.is_alive():
            self.scheduler_thread.join(timeout=10)
        
        # Wait for any active scrapes to complete (with timeout)
        max_wait = 300  # 5 minutes max wait
        start_wait = time.time()
        while self._active_scrapes and (time.time() - start_wait) < max_wait:
            time.sleep(1)
        
        if self._active_scrapes:
            logger.warning(f"Some scrapes still running after timeout: {list(self._active_scrapes.keys())}")
        
        logger.info("Scheduler stopped")
    
    def trigger_manual_scrape(self, tier: int, sources_list: Optional[List[Dict[str, Any]]] = None):
        """
        Manually trigger a scrape for a specific tier.
        
        Args:
            tier: Tier number (1, 2, 3, or 4)
            sources_list: Optional list of sources. If None, uses default for tier.
            
        Returns:
            Dictionary with scraping results
        """
        if sources_list is None:
            if tier == 1:
                sources_list = TIER_1_SOURCES
            elif tier == 2:
                sources_list = TIER_2_SOURCES
            elif tier == 3:
                sources_list = TIER_3_SOURCES
            else:
                sources_list = []
        
        logger.info(f"Manual scrape triggered for Tier {tier}")
        return self.run_scraper(tier, sources_list)
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get current scheduler status.
        
        Returns:
            Dictionary with status information
        """
        return {
            'running': self.running,
            'active_scrapes': list(self._active_scrapes.keys()),
            'scheduled_jobs': len(schedule.jobs),
            'next_run_times': [
                {
                    'job': str(job),
                    'next_run': job.next_run.isoformat() if job.next_run else None
                }
                for job in schedule.jobs
            ]
        }

