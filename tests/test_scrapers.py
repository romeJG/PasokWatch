"""
Test scraping engines
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.scrapers.base import RateLimiter, ScraperResult
from app.scrapers.html_scraper import HTMLScraper


class TestRateLimiter:
    """Test rate limiting functionality."""
    
    @pytest.mark.asyncio
    async def test_rate_limit_waits(self):
        """Test that rate limiter waits between requests."""
        limiter = RateLimiter(min_delay_seconds=0.1)
        
        # First request should be immediate
        import time
        start = time.time()
        await limiter.wait_if_needed("example.com")
        first_duration = time.time() - start
        
        # Second request should wait
        start = time.time()
        await limiter.wait_if_needed("example.com")
        second_duration = time.time() - start
        
        assert second_duration >= 0.09  # Allow some tolerance
        assert first_duration < 0.05
    
    @pytest.mark.asyncio
    async def test_rate_limit_per_domain(self):
        """Test rate limiting is per-domain."""
        limiter = RateLimiter(min_delay_seconds=0.1)
        
        import time
        start = time.time()
        
        # Request to domain 1
        await limiter.wait_if_needed("example.com")
        
        # Request to domain 2 should be immediate
        await limiter.wait_if_needed("other.com")
        
        duration = time.time() - start
        assert duration < 0.05


class TestScraperResult:
    """Test scraper result data class."""
    
    def test_to_dict(self):
        """Test conversion to dictionary."""
        result = ScraperResult(
            success=True,
            url="https://example.com",
            content_type="html",
            raw_content="<html></html>",
            extracted_text="Example",
            status_code=200,
        )
        
        d = result.to_dict()
        
        assert d["success"] is True
        assert d["url"] == "https://example.com"
        assert d["content_type"] == "html"
        assert d["raw_content"] == "<html></html>"
        assert d["extracted_text"] == "Example"
        assert d["status_code"] == 200


class TestHTMLScraper:
    """Test HTML scraping functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.scraper = HTMLScraper(
            rate_limit_seconds=0,  # Disable rate limiting for tests
            timeout_seconds=5,
        )
    
    @pytest.mark.asyncio
    async def test_scrape_success(self):
        """Test successful HTML scraping."""
        with patch('httpx.AsyncClient.get') as mock_get:
            # Mock response
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = "<html><head><title>Test</title></head><body>Hello World</body></html>"
            mock_response.headers = {}
            mock_get.return_value = mock_response
            
            result = await self.scraper.scrape("https://example.com")
            
            assert result.success is True
            assert result.status_code == 200
            assert "Hello World" in result.extracted_text
            assert result.metadata["title"] == "Test"
    
    @pytest.mark.asyncio
    async def test_scrape_404(self):
        """Test 404 response handling."""
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 404
            mock_get.return_value = mock_response
            
            result = await self.scraper.scrape("https://example.com/notfound")
            
            assert result.success is False
            assert result.status_code == 404
    
    @pytest.mark.asyncio
    async def test_scrape_removes_scripts(self):
        """Test that scripts and styles are removed."""
        with patch('httpx.AsyncClient.get') as mock_get:
            mock_response = MagicMock()
            mock_response.status_code = 200
            mock_response.text = """
                <html>
                    <head>
                        <script>alert('evil');</script>
                        <style>.hidden { display: none; }</style>
                    </head>
                    <body>Main content</body>
                </html>
            """
            mock_get.return_value = mock_response
            
            result = await self.scraper.scrape("https://example.com")
            
            assert "alert" not in result.extracted_text
            assert "display" not in result.extracted_text
            assert "Main content" in result.extracted_text
    
    @pytest.mark.asyncio
    async def test_scrape_timeout(self):
        """Test timeout handling."""
        with patch('httpx.AsyncClient.get') as mock_get:
            import httpx
            mock_get.side_effect = httpx.TimeoutException("Timeout")
            
            result = await self.scraper.scrape("https://example.com")
            
            assert result.success is False
            assert "Timeout" in result.error
    
    def test_extract_domain(self):
        """Test domain extraction from URLs."""
        scraper = HTMLScraper()
        
        assert scraper._extract_domain("https://example.com/page") == "example.com"
        assert scraper._extract_domain("http://sub.example.com/path") == "sub.example.com"
        assert scraper._extract_domain("https://example.com:8080/page") == "example.com:8080"
