"""
Base scraper interface and utilities
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Dict, Any
import asyncio


@dataclass
class ScraperResult:
    """Result of a scraping operation."""
    
    success: bool
    url: str
    content_type: str  # 'html', 'pdf', 'image', 'json'
    raw_content: str  # Raw content as string
    extracted_text: Optional[str] = None  # Extracted text for processing
    metadata: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    status_code: Optional[int] = None
    response_time_ms: Optional[float] = None
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "success": self.success,
            "url": self.url,
            "content_type": self.content_type,
            "raw_content": self.raw_content,
            "extracted_text": self.extracted_text,
            "metadata": self.metadata,
            "error": self.error,
            "status_code": self.status_code,
            "response_time_ms": self.response_time_ms,
        }


class RateLimiter:
    """
    Rate limiter for respectful scraping.
    
    Ensures minimum delay between requests to the same domain.
    """
    
    def __init__(self, min_delay_seconds: float = 5.0):
        self.min_delay = min_delay_seconds
        self._last_request: Dict[str, datetime] = {}
        self._lock = asyncio.Lock()
    
    async def wait_if_needed(self, domain: str) -> None:
        """Wait if necessary to respect rate limit for domain."""
        async with self._lock:
            last_request = self._last_request.get(domain)
            if last_request:
                elapsed = (datetime.now() - last_request).total_seconds()
                if elapsed < self.min_delay:
                    wait_time = self.min_delay - elapsed
                    await asyncio.sleep(wait_time)
            
            self._last_request[domain] = datetime.now()
    
    def record_request(self, domain: str) -> None:
        """Record a request time for domain."""
        self._last_request[domain] = datetime.now()


class BaseScraper(ABC):
    """
    Abstract base class for all scrapers.
    
    Provides common functionality like rate limiting and error handling.
    """
    
    def __init__(
        self,
        user_agent: str = "PasokWatch/1.0",
        timeout_seconds: float = 30.0,
        max_retries: int = 3,
        rate_limit_seconds: float = 5.0,
    ):
        self.user_agent = user_agent
        self.timeout = timeout_seconds
        self.max_retries = max_retries
        self.rate_limiter = RateLimiter(rate_limit_seconds)
    
    @abstractmethod
    async def scrape(self, url: str) -> ScraperResult:
        """
        Scrape content from URL.
        
        Args:
            url: URL to scrape
            
        Returns:
            ScraperResult with content and metadata
        """
        pass
    
    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL for rate limiting."""
        from urllib.parse import urlparse
        parsed = urlparse(url)
        return parsed.netloc or parsed.path.split("/")[0]
    
    def _get_headers(self) -> Dict[str, str]:
        """Get default headers for requests."""
        return {
            "User-Agent": self.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9,fil;q=0.8",
            "Accept-Encoding": "gzip, deflate",
            "Connection": "keep-alive",
        }
    
    async def _retry_request(self, func, url: str) -> Any:
        """Retry a request with exponential backoff."""
        last_error = None
        
        for attempt in range(self.max_retries):
            try:
                return await func(url)
            except Exception as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    wait_time = (2 ** attempt) * 0.5  # 0.5s, 1s, 2s
                    await asyncio.sleep(wait_time)
        
        raise last_error
