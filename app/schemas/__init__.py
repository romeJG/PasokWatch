"""
Pydantic schemas for API request/response validation
"""

from app.schemas.suspension import (
    SuspensionCreate,
    SuspensionUpdate,
    SuspensionResponse,
    SuspensionDetailResponse,
    SuspensionListResponse,
    SuspensionType,
    LevelScope,
    VerificationStatus,
    ReasonType,
)
from app.schemas.source import (
    SourceResponse,
    SourceListResponse,
    SourceType,
)
from app.schemas.city import (
    CityResponse,
    CityListResponse,
)
from app.schemas.health import (
    HealthResponse,
    HealthStatus,
)

__all__ = [
    # Suspension
    "SuspensionCreate",
    "SuspensionUpdate",
    "SuspensionResponse",
    "SuspensionDetailResponse",
    "SuspensionListResponse",
    "SuspensionType",
    "LevelScope",
    "VerificationStatus",
    "ReasonType",
    # Source
    "SourceResponse",
    "SourceListResponse",
    "SourceType",
    # City
    "CityResponse",
    "CityListResponse",
    # Health
    "HealthResponse",
    "HealthStatus",
]
