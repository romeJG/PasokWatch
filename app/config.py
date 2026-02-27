"""
Configuration settings for PasokWatch API
"""

from pydantic_settings import BaseSettings
from pydantic import Field
from typing import List
import os


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Application
    APP_NAME: str = Field(default="PasokWatch API", description="Application name")
    APP_VERSION: str = Field(default="1.0.0", description="Application version")
    API_HOST: str = Field(default="0.0.0.0", description="API host")
    API_PORT: int = Field(default=8000, description="API port")
    API_DEBUG: bool = Field(default=False, description="Debug mode")
    API_TITLE: str = Field(default="PasokWatch API", description="API title for docs")

    # Database
    DATABASE_URL: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/pasokwatch",
        description="PostgreSQL connection URL"
    )

    # Redis
    REDIS_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Redis connection URL"
    )

    # Security
    SECRET_KEY: str = Field(
        default="change-me-in-production",
        description="Secret key for JWT/signing"
    )
    API_KEY_HEADER: str = Field(
        default="X-API-Key",
        description="Header name for API key authentication"
    )

    # Scraping
    SCRAPER_USER_AGENT: str = Field(
        default="PasokWatch/1.0 (Suspension Monitoring System)",
        description="User-Agent header for scraping"
    )
    SCRAPER_RATE_LIMIT_SECONDS: int = Field(
        default=5,
        description="Minimum seconds between requests to same domain"
    )
    SCRAPER_TIMEOUT_SECONDS: int = Field(
        default=30,
        description="Request timeout in seconds"
    )
    SCRAPER_MAX_RETRIES: int = Field(
        default=3,
        description="Maximum retry attempts for failed requests"
    )

    # OCR
    OCR_LANGUAGES: str = Field(
        default="en,fil",
        description="Comma-separated OCR languages"
    )
    ENABLE_OCR: bool = Field(
        default=True,
        description="Enable OCR processing"
    )

    # Playwright (for JavaScript-heavy sites)
    ENABLE_PLAYWRIGHT: bool = Field(
        default=False,
        description="Enable Playwright for JS rendering"
    )

    # Monitoring
    PROMETHEUS_ENABLED: bool = Field(
        default=True,
        description="Enable Prometheus metrics"
    )
    LOG_LEVEL: str = Field(
        default="INFO",
        description="Logging level"
    )

    # NCR Cities (monitored)
    NCR_CITIES: List[str] = Field(
        default=[
            "Quezon City",
            "Manila",
            "Makati",
            "Taguig",
            "Pasig",
            "Mandaluyong",
            "San Juan",
            "Pasay",
            "Caloocan",
            "Malabon",
            "Navotas",
            "Valenzuela",
            "Marikina",
            "Parañaque",
            "Las Piñas",
            "Muntinlupa",
            "Pateros",
        ],
        description="List of NCR cities to monitor"
    )

    # Celery
    CELERY_BROKER_URL: str = Field(
        default="redis://localhost:6379/0",
        description="Celery broker URL"
    )
    CELERY_RESULT_BACKEND: str = Field(
        default="redis://localhost:6379/0",
        description="Celery result backend"
    )

    @property
    def ocr_languages(self) -> List[str]:
        """Parse OCR languages into list."""
        return [lang.strip() for lang in self.OCR_LANGUAGES.split(",")]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True
        extra = "ignore"


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get settings instance (for dependency injection)."""
    return settings
