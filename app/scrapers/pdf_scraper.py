"""
PDF scraper using pdfplumber
"""

import io
import httpx
from datetime import datetime
from typing import Optional
from app.scrapers.base import BaseScraper, ScraperResult
from app.config import settings


class PDFScraper(BaseScraper):
    """
    Scraper for PDF documents.
    
    Features:
    - Text extraction from PDFs
    - Table detection
    - Metadata extraction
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
            )
        return self._client
    
    async def close(self):
        """Close HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
    
    async def scrape(self, url: str) -> ScraperResult:
        """
        Scrape PDF content from URL.
        
        Args:
            url: URL to PDF
            
        Returns:
            ScraperResult with extracted text
        """
        domain = self._extract_domain(url)
        start_time = datetime.now()
        
        try:
            # Import pdfplumber here to avoid heavy import if not needed
            import pdfplumber
            
            # Respect rate limit
            await self.rate_limiter.wait_if_needed(domain)
            
            # Download PDF
            client = await self._get_client()
            response = await client.get(url)
            
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            self.rate_limiter.record_request(domain)
            
            if response.status_code >= 400:
                return ScraperResult(
                    success=False,
                    url=url,
                    content_type="pdf",
                    raw_content="",
                    error=f"HTTP {response.status_code}",
                    status_code=response.status_code,
                    response_time_ms=response_time,
                )
            
            # Check content type
            content_type = response.headers.get("content-type", "")
            if "pdf" not in content_type.lower() and not url.lower().endswith(".pdf"):
                return ScraperResult(
                    success=False,
                    url=url,
                    content_type="pdf",
                    raw_content="",
                    error="Not a PDF document",
                    status_code=response.status_code,
                    response_time_ms=response_time,
                )
            
            # Extract text from PDF
            pdf_bytes = response.content
            extracted_text = self._extract_pdf_text(pdf_bytes)
            
            # Extract metadata
            metadata = self._extract_pdf_metadata(pdf_bytes)
            
            return ScraperResult(
                success=True,
                url=url,
                content_type="pdf",
                raw_content=extracted_text,  # Store text as raw for PDFs
                extracted_text=extracted_text,
                metadata=metadata,
                status_code=response.status_code,
                response_time_ms=response_time,
            )
            
        except ImportError:
            return ScraperResult(
                success=False,
                url=url,
                content_type="pdf",
                raw_content="",
                error="pdfplumber not installed",
                response_time_ms=(datetime.now() - start_time).total_seconds() * 1000,
            )
        except Exception as e:
            return ScraperResult(
                success=False,
                url=url,
                content_type="pdf",
                raw_content="",
                error=f"PDF extraction error: {str(e)}",
                response_time_ms=(datetime.now() - start_time).total_seconds() * 1000,
            )
    
    def _extract_pdf_text(self, pdf_bytes: bytes) -> str:
        """Extract text from PDF bytes."""
        import pdfplumber
        
        text_parts = []
        
        with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text_parts.append(page_text)
                
                # Also try to extract tables
                tables = page.extract_tables()
                for table in tables:
                    for row in table:
                        row_text = " | ".join(str(cell) for cell in row if cell is not None)
                        if row_text.strip():
                            text_parts.append(row_text)
        
        return "\n\n".join(text_parts)
    
    def _extract_pdf_metadata(self, pdf_bytes: bytes) -> dict:
        """Extract metadata from PDF."""
        import pdfplumber
        
        metadata = {}
        
        try:
            with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
                if pdf.metadata:
                    metadata = {
                        "title": pdf.metadata.get("Title"),
                        "author": pdf.metadata.get("Author"),
                        "subject": pdf.metadata.get("Subject"),
                        "creator": pdf.metadata.get("Creator"),
                        "producer": pdf.metadata.get("Producer"),
                        "creation_date": pdf.metadata.get("CreationDate"),
                        "mod_date": pdf.metadata.get("ModDate"),
                        "page_count": len(pdf.pages),
                    }
        except Exception:
            pass
        
        # Filter out None values
        return {k: v for k, v in metadata.items() if v is not None}


# Singleton instance
_pdf_scraper: Optional[PDFScraper] = None


def get_pdf_scraper() -> PDFScraper:
    """Get singleton PDF scraper instance."""
    global _pdf_scraper
    if _pdf_scraper is None:
        _pdf_scraper = PDFScraper(
            user_agent=settings.SCRAPER_USER_AGENT,
            timeout_seconds=settings.SCRAPER_TIMEOUT_SECONDS,
            max_retries=settings.SCRAPER_MAX_RETRIES,
            rate_limit_seconds=settings.SCRAPER_RATE_LIMIT_SECONDS,
        )
    return _pdf_scraper
