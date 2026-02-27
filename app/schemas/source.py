"""
Source-related Pydantic schemas
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class SourceType(str, Enum):
    """Types of data sources."""
    DEPED = "deped"
    MMDA = "mmda"
    LGU = "lgu"
    NEWS = "news"
    PAGASA = "pagasa"
    NDRRMC = "ndrrmc"
    PCOO = "pcoo"


class SourceResponse(BaseModel):
    """Response schema for monitored sources."""
    
    id: str
    name: str
    source_type: str
    tier: int
    url: str
    scrape_method: str
    city: Optional[str] = None
    region: str = "NCR"
    is_active: bool = True
    last_scraped_at: Optional[datetime] = None
    last_success_at: Optional[datetime] = None
    consecutive_failures: int = 0
    health_status: str = "healthy"


class SourceListResponse(BaseModel):
    """List response for sources."""
    
    sources: List[SourceResponse]
    total: int
    by_tier: dict
