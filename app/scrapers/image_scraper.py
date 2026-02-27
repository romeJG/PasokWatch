"""
Image scraper with OCR support
"""

import io
import httpx
from datetime import datetime
from typing import Optional, List
from pathlib import Path
from app.scrapers.base import BaseScraper, ScraperResult
from app.config import settings


class ImageScraper(BaseScraper):
    """
    Scraper for image content with OCR.
    
    Features:
    - Image download
    - OCR text extraction (EasyOCR)
    - Image preprocessing
    - Multi-language support (English, Filipino)
    """
    
    def __init__(self, ocr_languages: Optional[List[str]] = None, **kwargs):
        super().__init__(**kwargs)
        self.ocr_languages = ocr_languages or settings.ocr_languages
        self._client: Optional[httpx.AsyncClient] = None
        self._ocr_reader = None
    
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
    
    def _get_ocr_reader(self):
        """Get or create OCR reader (lazy loading)."""
        if self._ocr_reader is None:
            try:
                import easyocr
                self._ocr_reader = easyocr.Reader(
                    self.ocr_languages,
                    gpu=False,  # Use CPU by default
                    verbose=False,
                )
            except ImportError:
                raise ImportError("easyocr not installed")
        return self._ocr_reader
    
    async def scrape(self, url: str) -> ScraperResult:
        """
        Scrape image content from URL and perform OCR.
        
        Args:
            url: URL to image
            
        Returns:
            ScraperResult with OCR-extracted text
        """
        domain = self._extract_domain(url)
        start_time = datetime.now()
        
        try:
            # Respect rate limit
            await self.rate_limiter.wait_if_needed(domain)
            
            # Download image
            client = await self._get_client()
            response = await client.get(url)
            
            response_time = (datetime.now() - start_time).total_seconds() * 1000
            self.rate_limiter.record_request(domain)
            
            if response.status_code >= 400:
                return ScraperResult(
                    success=False,
                    url=url,
                    content_type="image",
                    raw_content="",
                    error=f"HTTP {response.status_code}",
                    status_code=response.status_code,
                    response_time_ms=response_time,
                )
            
            # Check content type
            content_type = response.headers.get("content-type", "")
            image_bytes = response.content
            
            # Perform OCR
            extracted_text = self._perform_ocr(image_bytes)
            
            # Extract metadata
            metadata = {
                "content_type": content_type,
                "image_size": len(image_bytes),
            }
            
            return ScraperResult(
                success=True,
                url=url,
                content_type="image",
                raw_content="",  # Don't store binary in DB
                extracted_text=extracted_text,
                metadata=metadata,
                status_code=response.status_code,
                response_time_ms=response_time,
            )
            
        except ImportError as e:
            return ScraperResult(
                success=False,
                url=url,
                content_type="image",
                raw_content="",
                error=f"OCR not available: {str(e)}",
                response_time_ms=(datetime.now() - start_time).total_seconds() * 1000,
            )
        except Exception as e:
            return ScraperResult(
                success=False,
                url=url,
                content_type="image",
                raw_content="",
                error=f"Image/OCR error: {str(e)}",
                response_time_ms=(datetime.now() - start_time).total_seconds() * 1000,
            )
    
    def _perform_ocr(self, image_bytes: bytes) -> str:
        """
        Perform OCR on image bytes.
        
        Args:
            image_bytes: Raw image bytes
            
        Returns:
            Extracted text
        """
        try:
            import easyocr
            from PIL import Image
            import numpy as np
            import cv2
        except ImportError as e:
            raise ImportError(f"OCR dependencies not installed: {e}")
        
        # Load image
        image = Image.open(io.BytesIO(image_bytes))
        
        # Preprocess image for better OCR
        image_np = np.array(image)
        
        # Convert to BGR for OpenCV
        if len(image_np.shape) == 2:
            # Grayscale
            image_cv = cv2.cvtColor(image_np, cv2.COLOR_GRAY2BGR)
        elif image_np.shape[2] == 4:
            # RGBA to BGR
            image_cv = cv2.cvtColor(image_np, cv2.COLOR_RGBA2BGR)
        else:
            # RGB to BGR
            image_cv = cv2.cvtColor(image_np, cv2.COLOR_RGB2BGR)
        
        # Preprocessing steps
        # 1. Convert to grayscale
        gray = cv2.cvtColor(image_cv, cv2.COLOR_BGR2GRAY)
        
        # 2. Apply denoising
        denoised = cv2.fastNlMeansDenoising(gray, None, 30, 7, 21)
        
        # 3. Apply thresholding
        _, thresholded = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Perform OCR
        reader = self._get_ocr_reader()
        results = reader.readtext(thresholded)
        
        # Extract text from results
        text_parts = []
        for (bbox, text, confidence) in results:
            if confidence > 0.5:  # Filter low-confidence detections
                text_parts.append(text)
        
        return " ".join(text_parts)
    
    def preprocess_image(self, image_bytes: bytes) -> bytes:
        """
        Preprocess image for better OCR results.
        
        Returns preprocessed image bytes.
        """
        import cv2
        import numpy as np
        from PIL import Image
        
        image = Image.open(io.BytesIO(image_bytes))
        image_np = np.array(image)
        
        # Convert to OpenCV format
        if len(image_np.shape) == 2:
            image_cv = cv2.cvtColor(image_np, cv2.COLOR_GRAY2BGR)
        elif image_np.shape[2] == 4:
            image_cv = cv2.cvtColor(image_np, cv2.COLOR_RGBA2BGR)
        else:
            image_cv = cv2.cvtColor(image_np, cv2.COLOR_RGB2BGR)
        
        # Grayscale
        gray = cv2.cvtColor(image_cv, cv2.COLOR_BGR2GRAY)
        
        # Denoise
        denoised = cv2.fastNlMeansDenoising(gray, None, 30, 7, 21)
        
        # Threshold
        _, thresholded = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        # Save to bytes
        result = Image.fromarray(thresholded)
        output = io.BytesIO()
        result.save(output, format="PNG")
        return output.getvalue()


# Singleton instance
_image_scraper: Optional[ImageScraper] = None


def get_image_scraper() -> ImageScraper:
    """Get singleton image scraper instance."""
    global _image_scraper
    if _image_scraper is None:
        _image_scraper = ImageScraper(
            ocr_languages=settings.ocr_languages,
            user_agent=settings.SCRAPER_USER_AGENT,
            timeout_seconds=settings.SCRAPER_TIMEOUT_SECONDS,
            max_retries=settings.SCRAPER_MAX_RETRIES,
            rate_limit_seconds=settings.SCRAPER_RATE_LIMIT_SECONDS,
        )
    return _image_scraper
