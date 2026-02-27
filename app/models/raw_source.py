"""
RawSource model - stores immutable scraped content
"""

from sqlalchemy import Column, String, Text, DateTime
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from app.database import Base
import uuid


class RawSource(Base):
    """
    Stores raw scraped content before processing.
    
    This is an immutable audit trail - once created, records
    should never be modified to maintain data integrity.
    """
    
    __tablename__ = "raw_sources"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    source_id = Column(String(50), nullable=False, index=True)
    source_type = Column(String(20), nullable=False)  # 'deped', 'mmda', 'lgu', 'news'
    source_url = Column(Text, nullable=False)
    content_type = Column(String(20))  # 'html', 'pdf', 'image', 'json'
    raw_content = Column(Text, nullable=False)
    extracted_text = Column(Text)  # OCR/NLP extracted text
    extra_data = Column(JSONB)  # Flexible metadata storage
    scraped_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)

    def __repr__(self) -> str:
        data = self.extra_data or {}
        city = data.get('city', 'N/A')
        return f"<RawSource(id={self.id}, source_type={self.source_type}, city={city})>"

    def to_dict(self) -> dict:
        """Convert to dictionary (excluding raw content for API responses)."""
        return {
            "id": str(self.id),
            "source_id": self.source_id,
            "source_type": self.source_type,
            "source_url": self.source_url,
            "content_type": self.content_type,
            "extracted_text": self.extracted_text,
            "extra_data": self.extra_data,
            "scraped_at": self.scraped_at.isoformat() if self.scraped_at else None,
        }
