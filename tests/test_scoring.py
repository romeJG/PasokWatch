"""
Test confidence scoring
"""

import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import date
from app.scoring.calculator import ConfidenceCalculator, ScoringFactors
from app.models.suspension import SuspensionAnnouncement


class TestConfidenceCalculator:
    """Test confidence score calculation."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.mock_db = AsyncMock()
        self.calculator = ConfidenceCalculator(self.mock_db)
    
    def create_test_announcement(self, **kwargs):
        """Create a test announcement with defaults."""
        defaults = {
            'id': 'test-uuid',
            'city': 'Quezon City',
            'suspension_type': 'classes',
            'effective_date': date(2025, 10, 13),
            'source_tier': 1,
            'source_url': 'https://example.com',
            'verification_status': 'pending',
            'confidence_score': 0.0,
        }
        defaults.update(kwargs)
        
        announcement = MagicMock(spec=SuspensionAnnouncement)
        for key, value in defaults.items():
            setattr(announcement, key, value)
        return announcement
    
    @pytest.mark.asyncio
    async def test_tier1_source_score(self):
        """Test Tier 1 source gets high score."""
        announcement = self.create_test_announcement(source_tier=1)
        
        # Mock corroboration query
        self.mock_db.execute.return_value = MagicMock(scalar=lambda: 0)
        
        factors = await self.calculator.calculate(announcement)
        
        assert factors.source_tier_score == 0.4
        assert factors.total >= 0.4
    
    @pytest.mark.asyncio
    async def test_tier2_source_score(self):
        """Test Tier 2 source gets medium score."""
        announcement = self.create_test_announcement(source_tier=2)
        
        self.mock_db.execute.return_value = MagicMock(scalar=lambda: 0)
        
        factors = await self.calculator.calculate(announcement)
        
        assert factors.source_tier_score == 0.3
        assert factors.total >= 0.3
    
    @pytest.mark.asyncio
    async def test_tier3_source_score(self):
        """Test Tier 3 source gets lower score."""
        announcement = self.create_test_announcement(source_tier=3)
        
        self.mock_db.execute.return_value = MagicMock(scalar=lambda: 0)
        
        factors = await self.calculator.calculate(announcement)
        
        assert factors.source_tier_score == 0.2
        assert factors.total >= 0.2
    
    @pytest.mark.asyncio
    async def test_corroboration_bonus(self):
        """Test corroboration score bonus."""
        announcement = self.create_test_announcement()
        
        # Mock 2 corroborating announcements
        self.mock_db.execute.return_value = MagicMock(scalar=lambda: 2)
        
        factors = await self.calculator.calculate(announcement)
        
        assert factors.corroboration_score == 0.3
    
    @pytest.mark.asyncio
    async def test_pdf_format_bonus(self):
        """Test PDF format gets higher score."""
        announcement = self.create_test_announcement()
        
        self.mock_db.execute.return_value = MagicMock(scalar=lambda: 0)
        
        factors = await self.calculator.calculate(
            announcement,
            source_metadata={'content_type': 'pdf'}
        )
        
        assert factors.format_score == 0.15
    
    @pytest.mark.asyncio
    async def test_date_clarity_score(self):
        """Test date clarity scoring."""
        from datetime import time
        
        announcement = self.create_test_announcement(
            effective_date=date(2025, 10, 13),
            end_date=date(2025, 10, 14),
            is_whole_day=False,
            time_start=time(12, 0),
        )
        
        self.mock_db.execute.return_value = MagicMock(scalar=lambda: 0)
        
        factors = await self.calculator.calculate(announcement)
        
        assert factors.date_clarity_score == 0.1  # Max score
    
    def test_verification_status_thresholds(self):
        """Test verification status thresholds."""
        assert self.calculator.get_verification_status(0.90) == 'verified'
        assert self.calculator.get_verification_status(0.85) == 'verified'
        assert self.calculator.get_verification_status(0.70) == 'pending'
        assert self.calculator.get_verification_status(0.60) == 'pending'
        assert self.calculator.get_verification_status(0.50) == 'flagged'
        assert self.calculator.get_verification_status(0.30) == 'flagged'
    
    def test_scoring_factors_to_dict(self):
        """Test ScoringFactors conversion to dict."""
        factors = ScoringFactors(
            source_tier_score=0.4,
            corroboration_score=0.3,
            format_score=0.15,
            date_clarity_score=0.1,
            keyword_clarity_score=0.05,
            total=1.0,
        )
        
        d = factors.to_dict()
        
        assert d['source_tier'] == 0.4
        assert d['corroboration'] == 0.3
        assert d['format'] == 0.15
        assert d['date_clarity'] == 0.1
        assert d['keyword_clarity'] == 0.05
        assert d['total'] == 1.0
