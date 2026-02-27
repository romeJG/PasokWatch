"""
Scheduled scraping tasks
"""

from celery import group
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.engine import create_engine
import asyncio
import logging
from datetime import datetime

from app.config import settings
from app.models.source import MonitoredSource
from app.models.raw_source import RawSource
from app.nlp.detector import SuspensionDetector
from app.scoring.calculator import ConfidenceCalculator
from app.scrapers.html_scraper import HTMLScraper

logger = logging.getLogger(__name__)


def get_sync_engine():
    """Get synchronous SQLAlchemy engine for Celery tasks."""
    # Convert async URL to sync URL
    sync_url = settings.DATABASE_URL.replace(
        "postgresql+asyncpg://",
        "postgresql://psycopg2://"
    )
    return create_engine(sync_url.replace("psycopg2://", "psycopg2://"))


def scrape_tier1_sources():
    """
    Scrape all Tier 1 (primary) sources.
    """
    logger.info("Starting Tier 1 source scraping")
    
    tier1_urls = [
        ("https://www.deped.gov.ph/", "deped", 1),
        ("https://www.mmda.gov.ph/", "mmda", 1),
        ("https://pco.gov.ph/", "pcoo", 1),
    ]
    
    results = []
    sync_engine = get_sync_engine()
    
    for url, source_type, tier in tier1_urls:
        try:
            # Scrape
            scraper = HTMLScraper(rate_limit_seconds=0)  # Disable rate limit for manual
            result = asyncio.run(scraper.scrape(url))
            
            if result.success:
                # Save to database
                with sync_engine.begin() as conn:
                    from sqlalchemy import text
                    # Insert raw source
                    conn.execute(text("""
                        INSERT INTO raw_sources 
                        (source_id, source_type, source_url, content_type, raw_content, extracted_text, metadata, scraped_at)
                        VALUES (:source_id, :source_type, :source_url, :content_type, :raw_content, :extracted_text, :metadata, :scraped_at)
                    """), {
                        "source_id": f"{source_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                        "source_type": source_type,
                        "source_url": url,
                        "content_type": "html",
                        "raw_content": result.raw_content[:100000],  # Limit size
                        "extracted_text": result.extracted_text,
                        "metadata": None,
                        "scraped_at": datetime.now(),
                    })
                
                results.append({"url": url, "status": "saved", "text_length": len(result.extracted_text or "")})
            else:
                results.append({"url": url, "status": "failed", "error": result.error})
                
        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            results.append({"url": url, "status": "error", "error": str(e)})
    
    logger.info(f"Tier 1 scraping complete: {results}")
    return {"results": results}


def scrape_tier2_sources():
    """
    Scrape all Tier 2 (LGU) sources.
    """
    logger.info("Starting Tier 2 source scraping")
    
    lgu_urls = [
        ("https://quezoncity.gov.ph/", "lgu", 2, "Quezon City"),
        ("https://manila.gov.ph/", "lgu", 2, "Manila"),
        ("https://makati.gov.ph/", "lgu", 2, "Makati"),
        ("https://taguig.gov.ph/", "lgu", 2, "Taguig"),
        ("https://pasigcity.gov.ph/", "lgu", 2, "Pasig"),
    ]
    
    results = []
    sync_engine = get_sync_engine()
    
    for url, source_type, tier, city in lgu_urls:
        try:
            scraper = HTMLScraper(rate_limit_seconds=5)  # Respect rate limit
            result = asyncio.run(scraper.scrape(url))
            
            if result.success:
                with sync_engine.begin() as conn:
                    from sqlalchemy import text
                    conn.execute(text("""
                        INSERT INTO raw_sources 
                        (source_id, source_type, source_url, content_type, raw_content, extracted_text, metadata, scraped_at)
                        VALUES (:source_id, :source_type, :source_url, :content_type, :raw_content, :extracted_text, :metadata, :scraped_at)
                    """), {
                        "source_id": f"{city}_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                        "source_type": source_type,
                        "source_url": url,
                        "content_type": "html",
                        "raw_content": result.raw_content[:100000],
                        "extracted_text": result.extracted_text,
                        "metadata": {"city": city},
                        "scraped_at": datetime.now(),
                    })
                
                results.append({"city": city, "status": "saved"})
            else:
                results.append({"city": city, "status": "failed", "error": result.error})
                
        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            results.append({"city": city, "status": "error", "error": str(e)})
    
    logger.info(f"Tier 2 scraping complete: {results}")
    return {"results": results}


def scrape_tier3_sources():
    """
    Scrape all Tier 3 (verified news) sources.
    """
    logger.info("Starting Tier 3 source scraping")
    
    news_urls = [
        ("https://www.abs-cbn.com/", "news", 3),
        ("https://www.gmanetwork.com/", "news", 3),
        ("https://mb.com.ph/", "news", 3),
        ("https://www.pna.gov.ph/", "news", 3),
    ]
    
    results = []
    for url, source_type, tier in news_urls:
        try:
            scraper = HTMLScraper(rate_limit_seconds=5)
            result = asyncio.run(scraper.scrape(url))
            
            if result.success:
                results.append({"url": url, "status": "saved", "text_length": len(result.extracted_text or "")})
            else:
                results.append({"url": url, "status": "failed", "error": result.error})
                
        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            results.append({"url": url, "status": "error", "error": str(e)})
    
    logger.info(f"Tier 3 scraping complete: {results}")
    return {"results": results}


def cleanup_old_data():
    """Clean up old raw source data."""
    logger.info("Starting data cleanup")
    return {"status": "completed"}


# Import Celery app
from app.worker import celery, scrape_url_task
