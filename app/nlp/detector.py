"""
Suspension detection engine using NLP patterns
"""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from datetime import date, time, datetime
from app.nlp.patterns import SuspensionPatterns, CityMatcher, DateParser
from app.config import settings


@dataclass
class DetectionResult:
    """Result of suspension detection analysis."""
    
    is_suspension: bool = False
    confidence: float = 0.0
    
    # Extracted entities
    cities: List[str] = field(default_factory=list)
    suspension_type: Optional[str] = None  # 'classes', 'work', 'both'
    level_scope: Optional[str] = None  # 'all', 'public', 'private', etc.
    
    # Dates
    effective_date: Optional[date] = None
    end_date: Optional[date] = None
    is_whole_day: bool = True
    
    # Context
    reason: Optional[str] = None
    typhoon_name: Optional[str] = None
    signal_level: Optional[int] = None
    
    # Metadata
    matched_patterns: List[str] = field(default_factory=list)
    raw_text: Optional[str] = None
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "is_suspension": self.is_suspension,
            "confidence": self.confidence,
            "cities": self.cities,
            "suspension_type": self.suspension_type,
            "level_scope": self.level_scope,
            "effective_date": self.effective_date.isoformat() if self.effective_date else None,
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "is_whole_day": self.is_whole_day,
            "reason": self.reason,
            "typhoon_name": self.typhoon_name,
            "signal_level": self.signal_level,
            "matched_patterns": self.matched_patterns,
        }


class SuspensionDetector:
    """
    Detects suspension announcements from text.
    
    Uses pattern matching for Filipino/English text.
    """
    
    def __init__(self):
        self.suspension_triggers = SuspensionPatterns.get_suspension_triggers()
        self.scope_patterns = SuspensionPatterns.get_scope_patterns()
        self.type_patterns = SuspensionPatterns.get_type_patterns()
        self.reason_patterns = SuspensionPatterns.get_reason_patterns()
        self.signal_patterns = SuspensionPatterns.get_signal_patterns()
        self.city_matcher = CityMatcher()
    
    def detect(self, text: str, source_url: str = "") -> DetectionResult:
        """
        Analyze text for suspension announcements.
        
        Args:
            text: Text to analyze
            source_url: Source URL for context
            
        Returns:
            DetectionResult with findings
        """
        result = DetectionResult(raw_text=text)
        
        # Check if text contains suspension triggers
        trigger_matches = self._check_triggers(text)
        if not trigger_matches:
            result.is_suspension = False
            result.confidence = 0.0
            return result
        
        result.is_suspension = True
        result.matched_patterns.extend(trigger_matches)
        
        # Extract cities
        result.cities = self._extract_cities(text)
        
        # Determine suspension type
        result.suspension_type = self._extract_type(text)
        
        # Determine scope
        result.level_scope = self._extract_scope(text)
        
        # Extract dates
        dates = self._extract_dates(text)
        if dates:
            result.effective_date = dates[0]
            if len(dates) > 1:
                result.end_date = dates[-1]
        
        # Extract reason
        result.reason = self._extract_reason(text)
        
        # Extract typhoon name
        result.typhoon_name = self._extract_typhoon_name(text)
        
        # Extract signal level
        result.signal_level = self._extract_signal_level(text)
        
        # Calculate confidence
        result.confidence = self._calculate_confidence(result, source_url)
        
        return result
    
    def _check_triggers(self, text: str) -> List[str]:
        """Check for suspension trigger patterns."""
        matches = []
        for pattern in self.suspension_triggers:
            if pattern.search(text):
                matches.append(f"trigger:{pattern.pattern}")
        return matches
    
    def _extract_cities(self, text: str) -> List[str]:
        """Extract city names from text."""
        cities = self.city_matcher.find_cities(text)
        
        # Filter to only NCR cities from config
        ncr_cities = set(settings.NCR_CITIES)
        return [c for c in cities if c in ncr_cities]
    
    def _extract_type(self, text: str) -> Optional[str]:
        """Extract suspension type (classes, work, both)."""
        has_classes = False
        has_work = False
        
        for stype, patterns in self.type_patterns.items():
            for pattern in patterns:
                if pattern.search(text):
                    if stype == 'classes':
                        has_classes = True
                    elif stype == 'work':
                        has_work = True
        
        if has_classes and has_work:
            return 'both'
        elif has_classes:
            return 'classes'
        elif has_work:
            return 'work'
        
        # Default to classes if suspension mentioned but type unclear
        return 'classes'
    
    def _extract_scope(self, text: str) -> Optional[str]:
        """Extract scope of suspension."""
        for scope, patterns in self.scope_patterns.items():
            for pattern in patterns:
                if pattern.search(text):
                    return scope
        return 'all'  # Default to all levels
    
    def _extract_dates(self, text: str) -> List[date]:
        """Extract dates from text."""
        parser = DateParser()
        return parser.parse_dates(text)
    
    def _extract_reason(self, text: str) -> Optional[str]:
        """Extract reason for suspension."""
        for reason, patterns in self.reason_patterns.items():
            for pattern in patterns:
                if pattern.search(text):
                    return reason
        return None
    
    def _extract_typhoon_name(self, text: str) -> Optional[str]:
        """Extract typhoon name from text."""
        # Pattern: "Typhoon NAME" or "Bagyong NAME"
        patterns = [
            r'\b(?:typhoon|bagyo)\s+(?:ng\s+)?([A-Z][a-zA-Z]+)\b',
            r'\b([A-Z][a-zA-Z]+)\s+(?:typhoon|bagyo)\b',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).title()
        
        return None
    
    def _extract_signal_level(self, text: str) -> Optional[int]:
        """Extract PSWS signal level."""
        for pattern in self.signal_patterns:
            match = pattern.search(text)
            if match:
                try:
                    level = int(match.group(2) if match.lastindex >= 2 else match.group(1))
                    if 1 <= level <= 5:
                        return level
                except (ValueError, IndexError):
                    pass
        return None
    
    def _calculate_confidence(self, result: DetectionResult, source_url: str) -> float:
        """
        Calculate confidence score for detection.
        
        Factors:
        - Number of matched patterns
        - Presence of key entities (city, date, type)
        - Source URL domain
        """
        score = 0.0
        
        # Base score for having triggers
        score += 0.3
        
        # Pattern matches
        pattern_bonus = min(len(result.matched_patterns) * 0.1, 0.3)
        score += pattern_bonus
        
        # Entity presence
        if result.cities:
            score += 0.15
        if result.effective_date:
            score += 0.1
        if result.suspension_type:
            score += 0.05
        if result.reason:
            score += 0.05
        
        # Source domain bonus (official domains)
        official_domains = ['gov.ph', 'deped.gov.ph', 'mmda.gov.ph', 'ndrrmc.gov.ph']
        for domain in official_domains:
            if domain in source_url.lower():
                score += 0.1
                break
        
        return min(score, 1.0)


# Import re at module level (needed for patterns)
import re

# Singleton instance
_detector: Optional[SuspensionDetector] = None


def get_detector() -> SuspensionDetector:
    """Get singleton detector instance."""
    global _detector
    if _detector is None:
        _detector = SuspensionDetector()
    return _detector
