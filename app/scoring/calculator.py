"""
Confidence score calculator for suspension announcements
"""

from dataclasses import dataclass
from typing import Optional, List
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.suspension import SuspensionAnnouncement
from app.models.source import MonitoredSource


@dataclass
class ScoringFactors:
    """Breakdown of scoring factors."""
    
    source_tier_score: float = 0.0
    corroboration_score: float = 0.0
    format_score: float = 0.0
    date_clarity_score: float = 0.0
    keyword_clarity_score: float = 0.0
    
    total: float = 0.0
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "source_tier": round(self.source_tier_score, 2),
            "corroboration": round(self.corroboration_score, 2),
            "format": round(self.format_score, 2),
            "date_clarity": round(self.date_clarity_score, 2),
            "keyword_clarity": round(self.keyword_clarity_score, 2),
            "total": round(self.total, 2),
        }


class ConfidenceCalculator:
    """
    Calculates confidence scores for suspension announcements.
    
    Scoring breakdown:
    - Source tier: 0-0.4 (Tier 1 = 0.4, Tier 2 = 0.3, Tier 3 = 0.2)
    - Corroboration: 0-0.3 (multiple sources confirming)
    - Format: 0-0.15 (official memo/PDF format)
    - Date clarity: 0-0.1 (specific dates mentioned)
    - Keyword clarity: 0-0.05 (explicit suspension language)
    """
    
    # Tier weights
    TIER_WEIGHTS = {
        1: 0.4,  # Official government sources
        2: 0.3,  # LGU official sources
        3: 0.2,  # Verified news outlets
    }
    
    # Verification thresholds
    THRESHOLD_VERIFIED = 0.85
    THRESHOLD_PENDING = 0.60
    
    def __init__(self, db_session: AsyncSession):
        """
        Initialize calculator.
        
        Args:
            db_session: Async database session
        """
        self.db = db_session
    
    async def calculate(
        self,
        announcement: SuspensionAnnouncement,
        source_metadata: Optional[dict] = None,
    ) -> ScoringFactors:
        """
        Calculate confidence score for an announcement.
        
        Args:
            announcement: Suspension announcement to score
            source_metadata: Optional metadata from scraped source
            
        Returns:
            ScoringFactors with breakdown and total
        """
        factors = ScoringFactors()
        
        # 1. Source tier score (0-0.4)
        factors.source_tier_score = self.TIER_WEIGHTS.get(announcement.source_tier, 0.1)
        
        # 2. Corroboration score (0-0.3)
        factors.corroboration_score = await self._calculate_corroboration(announcement)
        
        # 3. Format score (0-0.15)
        factors.format_score = self._calculate_format_score(source_metadata or {})
        
        # 4. Date clarity score (0-0.1)
        factors.date_clarity_score = self._calculate_date_score(announcement)
        
        # 5. Keyword clarity score (0-0.05)
        factors.keyword_clarity_score = self._calculate_keyword_score(announcement)
        
        # Calculate total
        factors.total = min(
            factors.source_tier_score +
            factors.corroboration_score +
            factors.format_score +
            factors.date_clarity_score +
            factors.keyword_clarity_score,
            1.0
        )
        
        return factors
    
    async def _calculate_corroboration(self, announcement: SuspensionAnnouncement) -> float:
        """
        Calculate corroboration score.
        
        Checks for other announcements with similar:
        - City
        - Date
        - Type
        """
        # Query for similar announcements
        query = select(func.count(SuspensionAnnouncement.id)).where(
            SuspensionAnnouncement.city == announcement.city,
            SuspensionAnnouncement.effective_date == announcement.effective_date,
            SuspensionAnnouncement.suspension_type == announcement.suspension_type,
            SuspensionAnnouncement.id != announcement.id,
            SuspensionAnnouncement.verification_status.in_(['verified', 'pending']),
        )
        
        result = await self.db.execute(query)
        corroborating_count = result.scalar() or 0
        
        if corroborating_count >= 2:
            return 0.3
        elif corroborating_count == 1:
            return 0.15
        return 0.0
    
    def _calculate_format_score(self, metadata: dict) -> float:
        """
        Calculate format score based on source metadata.
        
        Higher scores for:
        - Official PDF memos
        - Documents with letterhead
        - Structured data (JSON/API)
        """
        content_type = metadata.get('content_type', '')
        
        # PDF from official source
        if content_type == 'pdf':
            return 0.15
        
        # JSON from API
        if content_type == 'json':
            return 0.12
        
        # HTML with official indicators
        title = metadata.get('title', '').lower()
        if any(word in title for word in ['memorandum', 'circular', 'order', 'advisory']):
            return 0.10
        
        # Standard HTML
        return 0.05
    
    def _calculate_date_score(self, announcement: SuspensionAnnouncement) -> float:
        """
        Calculate date clarity score.
        
        Higher scores for:
        - Specific dates
        - Date ranges
        - Future dates (planned suspensions)
        """
        score = 0.0
        
        # Has effective date
        if announcement.effective_date:
            score += 0.05
        
        # Has end date (range)
        if announcement.end_date:
            score += 0.03
        
        # Has specific times (not whole day)
        if not announcement.is_whole_day and announcement.time_start:
            score += 0.02
        
        return min(score, 0.1)
    
    def _calculate_keyword_score(self, announcement: SuspensionAnnouncement) -> float:
        """
        Calculate keyword clarity score.
        
        Based on explicit suspension language in the original text.
        """
        # This would ideally check the raw source text
        # For now, base it on reason clarity
        if announcement.reason:
            return 0.05
        return 0.0
    
    def get_verification_status(self, score: float) -> str:
        """
        Determine verification status from score.
        
        Args:
            score: Confidence score (0-1)
            
        Returns:
            Status string: 'verified', 'pending', or 'flagged'
        """
        if score >= self.THRESHOLD_VERIFIED:
            return 'verified'
        elif score >= self.THRESHOLD_PENDING:
            return 'pending'
        else:
            return 'flagged'
    
    async def get_corroborating_count(self, announcement: SuspensionAnnouncement) -> int:
        """Get count of corroborating announcements."""
        query = select(func.count(SuspensionAnnouncement.id)).where(
            SuspensionAnnouncement.city == announcement.city,
            SuspensionAnnouncement.effective_date == announcement.effective_date,
            SuspensionAnnouncement.suspension_type == announcement.suspension_type,
            SuspensionAnnouncement.id != announcement.id,
            SuspensionAnnouncement.verification_status.in_(['verified', 'pending']),
        )
        
        result = await self.db.execute(query)
        return result.scalar() or 0
