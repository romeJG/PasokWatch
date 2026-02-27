"""
MonitoredSource model - tracks data sources being scraped
"""

from sqlalchemy import Column, String, Text, DateTime, Boolean, Integer
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from app.database import Base
import uuid


class MonitoredSource(Base):
    """
    Tracks monitored data sources with scraping status.
    """
    
    __tablename__ = "monitored_sources"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Source identification
    name = Column(String(100), nullable=False)
    source_type = Column(String(20), nullable=False)  # 'deped', 'mmda', 'lgu', 'news'
    tier = Column(Integer, nullable=False)  # 1, 2, 3
    
    # URLs to scrape
    url = Column(Text, nullable=False)
    scrape_method = Column(String(20), default="html")  # 'html', 'rss', 'api', 'pdf'
    
    # City/region coverage
    city = Column(String(100))  # NULL for national sources
    region = Column(String(50), default="NCR")
    
    # Scraping status
    is_active = Column(Boolean, default=True)
    last_scraped_at = Column(DateTime(timezone=True))
    last_success_at = Column(DateTime(timezone=True))
    last_error = Column(Text)
    consecutive_failures = Column(Integer, default=0)
    
    # Rate limiting
    rate_limit_seconds = Column(Integer, default=300)  # 5 minutes default
    last_request_at = Column(DateTime(timezone=True))

    # Additional config
    extra_config = Column(String)  # JSON string for additional config
    notes = Column(Text)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    def __repr__(self) -> str:
        return f"<MonitoredSource(name={self.name}, tier={self.tier}, active={self.is_active})>"
    
    def to_dict(self) -> dict:
        """Convert to dictionary for API responses."""
        return {
            "id": str(self.id),
            "name": self.name,
            "source_type": self.source_type,
            "tier": self.tier,
            "url": self.url,
            "scrape_method": self.scrape_method,
            "city": self.city,
            "region": self.region,
            "is_active": self.is_active,
            "last_scraped_at": self.last_scraped_at.isoformat() if self.last_scraped_at else None,
            "last_success_at": self.last_success_at.isoformat() if self.last_success_at else None,
            "consecutive_failures": self.consecutive_failures,
            "rate_limit_seconds": self.rate_limit_seconds,
            "health_status": self._get_health_status(),
        }
    
    def _get_health_status(self) -> str:
        """Determine health status based on failures."""
        if not self.is_active:
            return "inactive"
        if self.consecutive_failures >= 5:
            return "critical"
        if self.consecutive_failures >= 3:
            return "warning"
        if self.consecutive_failures == 0:
            return "healthy"
        return "degraded"
