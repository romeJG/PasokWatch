"""
Celery worker configuration and tasks
"""

from celery import Celery
from celery.schedules import crontab
from app.config import settings


# Create Celery application
celery = Celery(
    "pasokwatch",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.tasks.scraping"],
)

# Configure Celery
celery.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Manila",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minute timeout
    task_soft_time_limit=240,
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=100,
)

# Scheduled tasks (Celery Beat)
celery.conf.beat_schedule = {
    # Tier 1 sources - every 15 minutes during business hours
    "scrape-tier1-business-hours": {
        "task": "app.tasks.scraping.scrape_tier1_sources",
        "schedule": crontab(minute="*/15", hour="6-20"),
    },
    # Tier 1 sources - every hour outside business hours
    "scrape-tier1-off-hours": {
        "task": "app.tasks.scraping.scrape_tier1_sources",
        "schedule": crontab(minute="0"),
    },
    # Tier 2 sources - every 30 minutes
    "scrape-tier2-sources": {
        "task": "app.tasks.scraping.scrape_tier2_sources",
        "schedule": crontab(minute="*/30"),
    },
    # Tier 3 sources - every hour
    "scrape-tier3-sources": {
        "task": "app.tasks.scraping.scrape_tier3_sources",
        "schedule": crontab(minute="0"),
    },
    # Daily cleanup of old data
    "cleanup-old-data": {
        "task": "app.tasks.scraping.cleanup_old_data",
        "schedule": crontab(hour="3", minute="0"),  # 3 AM daily
    },
}


@celery.task(bind=True, max_retries=3)
def scrape_url_task(self, url: str, source_type: str, content_type: str = "html"):
    """
    Scrape a single URL.
    
    Args:
        url: URL to scrape
        source_type: Type of source (deped, mmda, lgu, news)
        content_type: Content type (html, pdf, image)
    """
    try:
        import asyncio
        from app.scrapers.html_scraper import get_html_scraper
        from app.scrapers.pdf_scraper import get_pdf_scraper
        from app.scrapers.image_scraper import get_image_scraper
        
        # Select appropriate scraper
        if content_type == "html":
            scraper = get_html_scraper()
        elif content_type == "pdf":
            scraper = get_pdf_scraper()
        elif content_type == "image":
            scraper = get_image_scraper()
        else:
            raise ValueError(f"Unknown content type: {content_type}")
        
        # Run scraper
        result = asyncio.run(scraper.scrape(url))
        
        if not result.success:
            raise Exception(f"Scraping failed: {result.error}")
        
        return {
            "success": True,
            "url": url,
            "content_type": content_type,
            "extracted_text": result.extracted_text,
            "metadata": result.metadata,
        }
        
    except Exception as exc:
        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))


@celery.task
def process_scraped_content(raw_source_id: str):
    """
    Process scraped content with NLP pipeline.
    
    Args:
        raw_source_id: ID of the raw source record
    """
    # Would implement NLP processing here
    # For now, just a placeholder
    return {"processed": raw_source_id}


@celery.task
def health_check_task():
    """Simple health check task."""
    return {"status": "healthy", "timestamp": time.time()}


import time
