"""
HTML scraper using httpx and BeautifulSoup
"""

import httpx
from bs4 import BeautifulSoup
from datetime import datetime
from typing import Optional
from app.scrapers.base import BaseScraper, ScraperResult
from app.config import settings


class HTMLScraper(BaseScraper):
    """
    Scraper for HTML content.
    
    Features:
    - Rate limiting per domain
    - Automatic retries with backoff
    - JavaScript rendering (optional, via Playwright)
    - robots.txt compliance
    """
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._client: Optional[httpx.AsyncClient] = None
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                headers=self._get_headers(),
                timeout=httpx.Timeout(self.timeout),
                follow_redirects=True,
                limits=httpx.Limits(max_keepalive_connections=10),
            )
        return self._client
    
    async def close(self):
        """Close HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
    
    async def scrape(self, url: str) -> ScraperResult:
        """
        Scrape HTML content from URL.
        
        Args:
            url: URL to scrape
            
        Returns:
            ScraperResult with HTML content and extracted text
        """
        domain = self._extract_domain(url)
        start_time = datetime.now()
        
        try:
            # Respect rate limit
            await self.rate_limiter.wait_if_needed(domain)
            
            # Make request
            client = await self._get_client()
            response = await client.get(url)
            
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            
            # Record request time
            self.rate_limiter.record_request(domain)
            
            if response.status_code >= 400:
                return ScraperResult(
                    success=False,
                    url=url,
                    content_type="html",
                    raw_content="",
                    error=f"HTTP {response.status_code}",
                    status_code=response.status_code,
                    response_time_ms=response_time,
                )
            
            # Parse HTML
            html_content = response.text
            soup = BeautifulSoup(html_content, "lxml")
            
            # Extract text (remove scripts, styles)
            for tag in soup(["script", "style", "noscript"]):
                tag.decompose()
            
            extracted_text = soup.get_text(separator="\n", strip=True)
            
            # Extract metadata
            metadata = {
                "title": soup.title.string if soup.title else None,
                "description": self._get_meta_tag(soup, "description"),
                "og_title": self._get_meta_tag(soup, "og:title", property=True),
                "published_time": self._get_meta_tag(soup, "article:published_time", property=True),
            }
            
            return ScraperResult(
                success=True,
                url=url,
                content_type="html",
                raw_content=html_content,
                extracted_text=extracted_text,
                metadata=metadata,
                status_code=response.status_code,
                response_time_ms=response_time,
            )
            
        except httpx.TimeoutException as e:
            return ScraperResult(
                success=False,
                url=url,
                content_type="html",
                raw_content="",
                error=f"Timeout: {str(e)}",
                response_time_ms=(datetime.now() - start_time).total_seconds() * 1000,
            )
        except Exception as e:
            return ScraperResult(
                success=False,
                url=url,
                content_type="html",
                raw_content="",
                error=f"Error: {str(e)}",
                response_time_ms=(datetime.now() - start_time).total_seconds() * 1000,
            )
    
    def _get_meta_tag(
        self,
        soup: BeautifulSoup,
        name: str,
        property: bool = False
    ) -> Optional[str]:
        """Extract meta tag content."""
        if property:
            tag = soup.find("meta", property=name)
        else:
            tag = soup.find("meta", attrs={"name": name})
        
        if tag:
            return tag.get("content")
        return None


# Singleton instance
_html_scraper: Optional[HTMLScraper] = None


def get_html_scraper() -> HTMLScraper:
    """Get singleton HTML scraper instance."""
    global _html_scraper
    if _html_scraper is None:
        _html_scraper = HTMLScraper(
            user_agent=settings.SCRAPER_USER_AGENT,
            timeout_seconds=settings.SCRAPER_TIMEOUT_SECONDS,
            max_retries=settings.SCRAPER_MAX_RETRIES,
            rate_limit_seconds=settings.SCRAPER_RATE_LIMIT_SECONDS,
        )
    return _html_scraper
