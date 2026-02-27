"""
City-related Pydantic schemas
"""

from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class CityStatus(BaseModel):
    """Status of a monitored city."""
    
    name: str
    has_active_suspensions: bool = False
    active_count: int = 0
    last_announcement_at: Optional[datetime] = None


class CityResponse(BaseModel):
    """Response schema for city information."""
    
    name: str
    region: str = "NCR"
    is_monitored: bool = True
    status: CityStatus


class CityListResponse(BaseModel):
    """List response for cities."""
    
    cities: List[CityResponse]
    total: int
    with_active_suspensions: int
