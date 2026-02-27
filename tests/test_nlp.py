"""
Test NLP suspension detection
"""

import pytest
from datetime import date
from app.nlp.detector import SuspensionDetector, DetectionResult
from app.nlp.patterns import CityMatcher, DateParser


class TestSuspensionDetector:
    """Test suspension detection from text."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.detector = SuspensionDetector()
    
    def test_detect_english_suspension(self):
        """Test detection of English suspension announcement."""
        text = "Classes are suspended in Quezon City on October 13, 2025 due to typhoon."
        result = self.detector.detect(text)
        
        assert result.is_suspension is True
        assert "Quezon City" in result.cities
        assert result.suspension_type == "classes"
        assert result.reason == "typhoon"
        assert result.confidence > 0.5
    
    def test_detect_filipino_suspension(self):
        """Test detection of Filipino suspension announcement."""
        text = "Walang pasok sa Quezon City bukas dahil sa bagyo."
        result = self.detector.detect(text)
        
        assert result.is_suspension is True
        assert "Quezon City" in result.cities
        assert result.reason == "typhoon"
    
    def test_detect_both_classes_and_work(self):
        """Test detection of both classes and work suspension."""
        text = "Classes and work are suspended in Makati today."
        result = self.detector.detect(text)
        
        assert result.is_suspension is True
        assert result.suspension_type == "both"
    
    def test_detect_public_schools_only(self):
        """Test detection of public school suspension."""
        text = "Face-to-face classes in public schools are suspended in Pasig."
        result = self.detector.detect(text)
        
        assert result.is_suspension is True
        assert result.level_scope == "public"
    
    def test_no_suspension(self):
        """Test text without suspension."""
        text = "Classes will resume tomorrow in Quezon City."
        result = self.detector.detect(text)
        
        assert result.is_suspension is False
        assert result.confidence == 0.0
    
    def test_extract_typhoon_name(self):
        """Test extraction of typhoon name."""
        text = "Classes suspended due to Typhoon Uwan in Metro Manila."
        result = self.detector.detect(text)
        
        assert result.typhoon_name is not None
        assert result.typhoon_name.lower() == "uwan"
    
    def test_extract_signal_level(self):
        """Test extraction of PSWS signal level."""
        text = "Signal No. 2 raised over NCR. Classes suspended."
        result = self.detector.detect(text)
        
        assert result.signal_level == 2
    
    def test_multiple_cities(self):
        """Test detection of multiple cities."""
        text = "Classes suspended in Quezon City, Manila, and Makati."
        result = self.detector.detect(text)
        
        assert len(result.cities) >= 2
        assert "Quezon City" in result.cities
        assert "Manila" in result.cities
        assert "Makati" in result.cities


class TestCityMatcher:
    """Test city name matching."""
    
    def test_find_city_exact(self):
        """Test exact city match."""
        text = "Suspension in Quezon City"
        cities = CityMatcher.find_cities(text)
        
        assert "Quezon City" in cities
    
    def test_find_city_alias(self):
        """Test city alias match."""
        text = "Walang pasok sa QC"
        cities = CityMatcher.find_cities(text)
        
        assert "Quezon City" in cities
    
    def test_is_ncr_city(self):
        """Test NCR city validation."""
        assert CityMatcher.is_ncr_city("Quezon City") is True
        assert CityMatcher.is_ncr_city("QC") is True
        assert CityMatcher.is_ncr_city("Cebu City") is False
    
    def test_normalize_city(self):
        """Test city name normalization."""
        assert CityMatcher.normalize_city("QC") == "Quezon City"
        assert CityMatcher.normalize_city("Quezon City") == "Quezon City"


class TestDateParser:
    """Test date parsing from text."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.parser = DateParser(reference_date=date(2025, 10, 12))
    
    def test_parse_english_date(self):
        """Test parsing English date format."""
        text = "October 13, 2025"
        dates = self.parser.parse_dates(text)
        
        assert len(dates) > 0
        assert dates[0] == date(2025, 10, 13)
    
    def test_parse_filipino_date(self):
        """Test parsing Filipino date format."""
        text = "Oktubre 13, 2025"
        dates = self.parser.parse_dates(text)
        
        assert len(dates) > 0
        assert dates[0] == date(2025, 10, 13)
    
    def test_parse_numeric_date(self):
        """Test parsing numeric date format."""
        text = "10/13/2025"
        dates = self.parser.parse_dates(text)
        
        assert len(dates) > 0
        assert dates[0] == date(2025, 10, 13)
    
    def test_parse_relative_date_today(self):
        """Test parsing relative date 'today'."""
        text = "Classes suspended today"
        dates = self.parser.parse_dates(text)
        
        assert len(dates) > 0
        assert dates[0] == date(2025, 10, 12)
    
    def test_parse_relative_date_tomorrow(self):
        """Test parsing relative date 'tomorrow'."""
        text = "Walang pasok tomorrow"
        dates = self.parser.parse_dates(text)
        
        assert len(dates) > 0
        assert dates[0] == date(2025, 10, 13)
