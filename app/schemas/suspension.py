"""
Suspension-related Pydantic schemas
"""

from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List
from datetime import date, time, datetime
from enum import Enum


class SuspensionType(str, Enum):
    """Types of suspensions."""
    CLASSES = "classes"
    WORK = "work"
    BOTH = "both"


class LevelScope(str, Enum):
    """Scope of suspension levels."""
    ALL = "all"
    PUBLIC = "public"
    PRIVATE = "private"
    COLLEGE = "college"
    K12 = "k12"
    ECCD = "eccd"  # Early Childhood Care and Development


class VerificationStatus(str, Enum):
    """Verification status of announcements."""
    PENDING = "pending"
    VERIFIED = "verified"
    FLAGGED = "flagged"
    RETRACTED = "retracted"


class ReasonType(str, Enum):
    """Reasons for suspension."""
    TYPHOON = "typhoon"
    FLOODING = "flooding"
    HABAGAT = "habagat"
    EARTHQUAKE = "earthquake"
    HEALTH = "health"
    SPECIAL_HOLIDAY = "special_holiday"
    POWER_OUTAGE = "power_outage"
    OTHER = "other"


# Request schemas
class SuspensionCreate(BaseModel):
    """Schema for creating a suspension announcement."""
    
    city: str = Field(..., min_length=1, max_length=100, description="City name")
    barangays: Optional[List[str]] = Field(None, description="Specific barangays")
    suspension_type: SuspensionType = Field(..., description="Type of suspension")
    level_scope: LevelScope = Field(default=LevelScope.ALL, description="Scope of levels affected")
    effective_date: date = Field(..., description="Effective date")
    end_date: Optional[date] = Field(None, description="End date if different from effective")
    time_start: Optional[time] = Field(None, description="Start time if not whole day")
    time_end: Optional[time] = Field(None, description="End time if not whole day")
    is_whole_day: bool = Field(default=True, description="Whether it's whole day")
    reason: Optional[ReasonType] = Field(None, description="Reason for suspension")
    typhoon_name: Optional[str] = Field(None, max_length=50, description="Typhoon name if applicable")
    signal_level: Optional[int] = Field(None, ge=1, le=5, description="PSWS signal level")
    source_url: str = Field(..., description="Source URL")
    source_tier: int = Field(..., ge=1, le=3, description="Source tier (1-3)")
    announced_at: Optional[datetime] = Field(None, description="When announced")
    raw_source_id: Optional[str] = Field(None, description="Reference to raw source")


class SuspensionUpdate(BaseModel):
    """Schema for updating a suspension announcement."""
    
    city: Optional[str] = Field(None, min_length=1, max_length=100)
    barangays: Optional[List[str]] = None
    suspension_type: Optional[SuspensionType] = None
    level_scope: Optional[LevelScope] = None
    effective_date: Optional[date] = None
    end_date: Optional[date] = None
    time_start: Optional[time] = None
    time_end: Optional[time] = None
    is_whole_day: Optional[bool] = None
    reason: Optional[ReasonType] = None
    typhoon_name: Optional[str] = Field(None, max_length=50)
    signal_level: Optional[int] = Field(None, ge=1, le=5)
    confidence_score: Optional[float] = Field(None, ge=0.0, le=1.0)
    verification_status: Optional[VerificationStatus] = None


# Response schemas
class SuspensionResponse(BaseModel):
    """Basic suspension response for list views."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    city: str
    suspension_type: str
    level_scope: str
    effective_date: date
    end_date: Optional[date] = None
    is_whole_day: bool = True
    reason: Optional[str] = None
    confidence_score: float = 0.0
    verification_status: str = "pending"


class SourceInfo(BaseModel):
    """Source information in detailed response."""
    
    source_id: str
    source_type: str
    raw_url: str


class SuspensionDetailResponse(BaseModel):
    """Detailed suspension response with source info."""
    
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    city: str
    barangays: Optional[List[str]] = None
    suspension_type: str
    level_scope: str
    effective_date: date
    end_date: Optional[date] = None
    time_start: Optional[time] = None
    time_end: Optional[time] = None
    is_whole_day: bool = True
    reason: Optional[str] = None
    typhoon_name: Optional[str] = None
    signal_level: Optional[int] = None
    source_url: str
    source_tier: int
    announced_at: Optional[datetime] = None
    confidence_score: float = 0.0
    verification_status: str = "pending"
    created_at: datetime
    source: Optional[SourceInfo] = None
    corroborating_count: int = 0


class MetaInfo(BaseModel):
    """Pagination/metadata for list responses."""
    
    total: int
    last_updated: datetime
    data_freshness_minutes: int


class SuspensionListResponse(BaseModel):
    """List response for suspensions."""
    
    data: List[SuspensionResponse]
    meta: MetaInfo
