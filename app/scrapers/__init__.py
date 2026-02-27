"""
Scraping engines for PasokWatch
"""

from app.scrapers.base import BaseScraper, ScraperResult
from app.scrapers.html_scraper import HTMLScraper
from app.scrapers.pdf_scraper import PDFScraper
from app.scrapers.image_scraper import ImageScraper

__all__ = [
    "BaseScraper",
    "ScraperResult",
    "HTMLScraper",
    "PDFScraper",
    "ImageScraper",
]
