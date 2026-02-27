"""
SuspensionAnnouncement model - stores parsed suspension data
"""

from sqlalchemy import (
    Column, String, Text, DateTime, Date, Time, Integer, Boolean, Numeric,
    ForeignKey
)
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base
import uuid


class SuspensionAnnouncement(Base):
    """
    Stores parsed suspension announcements with confidence scoring.
    """
    
    __tablename__ = "suspension_announcements"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Foreign key to raw source
    raw_source_id = Column(UUID(as_uuid=True), ForeignKey("raw_sources.id"), nullable=True)
    raw_source = relationship("RawSource", backref="suspension_announcements")
    
    # Location
    region = Column(String(50), default="NCR")
    city = Column(String(100), nullable=False, index=True)
    barangays = Column(ARRAY(String))  # Optional: specific barangays
    
    # Suspension details
    suspension_type = Column(String(20), nullable=False)  # 'classes', 'work', 'both'
    level_scope = Column(String(50))  # 'all', 'public', 'private', 'college', 'k12'
    
    # Timing
    effective_date = Column(Date, nullable=False, index=True)
    end_date = Column(Date)
    time_start = Column(Time)
    time_end = Column(Time)
    is_whole_day = Column(Boolean, default=True)
    
    # Context
    reason = Column(String(100))  # 'typhoon', 'flooding', 'earthquake', 'health', 'special_holiday'
    typhoon_name = Column(String(50))
    signal_level = Column(Integer)  # PSWS level
    
    # Source tracking
    source_url = Column(Text, nullable=False)
    source_tier = Column(Integer, nullable=False)  # 1, 2, 3
    announced_at = Column(DateTime(timezone=True))
    
    # Quality metrics
    confidence_score = Column(Numeric(3, 2), default=0.0)
    verification_status = Column(String(20), default="pending")  # 'pending', 'verified', 'flagged', 'retracted'
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    def __repr__(self) -> str:
        return f"<SuspensionAnnouncement(city={self.city}, type={self.suspension_type}, date={self.effective_date})>"
    
    def to_dict(self) -> dict:
        """Convert to dictionary for API responses."""
        return {
            "id": str(self.id),
            "city": self.city,
            "barangays": self.barangays,
            "suspension_type": self.suspension_type,
            "level_scope": self.level_scope,
            "effective_date": self.effective_date.isoformat() if self.effective_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "time_start": self.time_start.isoformat() if self.time_start else None,
            "time_end": self.time_end.isoformat() if self.time_end else None,
            "is_whole_day": self.is_whole_day,
            "reason": self.reason,
            "typhoon_name": self.typhoon_name,
            "signal_level": self.signal_level,
            "source_url": self.source_url,
            "source_tier": self.source_tier,
            "announced_at": self.announced_at.isoformat() if self.announced_at else None,
            "confidence_score": float(self.confidence_score) if self.confidence_score else 0.0,
            "verification_status": self.verification_status,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
    
    def to_detail_dict(self, include_source: bool = True) -> dict:
        """Convert to detailed dictionary with source info."""
        result = self.to_dict()
        if include_source and self.raw_source:
            result["source"] = {
                "source_id": self.raw_source.source_id,
                "source_type": self.raw_source.source_type,
                "raw_url": self.raw_source.source_url,
            }
        return result


class AnnouncementCorrelation(Base):
    """
    Tracks correlations between announcements from different sources.
    """
    
    __tablename__ = "announcement_correlations"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    primary_announcement_id = Column(
        UUID(as_uuid=True),
        ForeignKey("suspension_announcements.id"),
        nullable=False
    )
    correlated_announcement_id = Column(
        UUID(as_uuid=True),
        ForeignKey("suspension_announcements.id"),
        nullable=False
    )
    
    correlation_type = Column(String(20), nullable=False)  # 'confirms', 'contradicts', 'updates'
    confidence_delta = Column(Numeric(3, 2))
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Unique constraint to prevent duplicate correlations
    __table_args__ = (
        # Prevent self-correlation and duplicate pairs
        # (enforced at application level for simplicity)
    )
    
    def __repr__(self) -> str:
        return f"<AnnouncementCorrelation({self.correlation_type}): {self.primary_announcement_id} -> {self.correlated_announcement_id}>"
