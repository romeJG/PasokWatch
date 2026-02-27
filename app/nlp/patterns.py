"""
Pattern definitions for Filipino/English suspension detection
"""

import re
from typing import Dict, List, Optional, Tuple
from datetime import datetime, date
from app.config import settings


class SuspensionPatterns:
    """
    Regex patterns for detecting suspension announcements.
    
    Supports both Filipino and English text.
    """
    
    # Main suspension triggers
    SUSPENSION_TRIGGERS = [
        # Filipino
        r'\bwalang\s*(?:pasok|klase|trabaho)\b',
        r'\b(ipinagpaliban|kanselado|sinuspendido|suspendido)\b',
        r'\bhindi\s*(?:muna|na)\s*(?:papasukin|papasok|may\s*klase)\b',
        r'\b(walang\s*(?:pag-aaral|pagtuturo))\b',
        
        # English
        r'\b(classes?\s*(?:are\s*)?suspended)\b',
        r'\b(work\s*(?:is\s*)?suspended)\b',
        r'\b(suspension\s*of\s*(?:classes?|work))\b',
        r'\b(no\s*(?:classes?|work))\b',
        r'\b(cancel(l?ed|ing))\b',
    ]
    
    # Scope indicators
    SCOPE_PATTERNS = {
        'all': [
            r'\b(all\s*levels?)\b',
            r'\b(lahat\s*(?:ng\s*)?(?:lebel|antig))\b',
            r'\b(kindergarten\s*(?:to|through)\s*senior\s*(?:high)?)\b',
            r'\b(pre-school\s*(?:to|through)\s*college)\b',
            r'\b( preschool|pre-school|preschool|Kinder|kindergarten).*\b( senior\s*high|college)\b',
        ],
        'public': [
            r'\b(public\s*(?:schools?|employees?))\b',
            r'\b(pampublikong\s*(?:paaralan|empleyado))\b',
            r'\b(DepEd\s*(?:schools?|offices?))\b',
        ],
        'private': [
            r'\b(private\s*(?:schools?|employees?))\b',
            r'\b(pribadong\s*(?:paaralan|empleyado))\b',
        ],
        'college': [
            r'\b(college|university|tertiary)\b',
            r'\b(higher\s*education)\b',
        ],
        'k12': [
            r'\b(elementary|high\s*school|K-12|k12)\b',
            r'\b(grade\s*\d|kindergarten|preschool)\b',
        ],
        'eccd': [
            r'\b(ECCD|early\s*childhood|day\s*care)\b',
        ],
    }
    
    # Suspension type indicators
    TYPE_PATTERNS = {
        'classes': [
            r'\b(classes?|klase|pag-aaral|pagtuturo|face-to-face|onsite)\b',
        ],
        'work': [
            r'\b(work|trabaho|government\s*offices|employees?)\b',
        ],
    }
    
    # Reason patterns
    REASON_PATTERNS = {
        'typhoon': [
            r'\b(bagyo|typhoon|tropical\s*(?:cyclone|depression|storm))\b',
            r'\b(TD|TS|TY|STS)\s*\d+\b',  # Tropical cyclone codes
        ],
        'flooding': [
            r'\b(baha|flooding|flood)\b',
        ],
        'habagat': [
            r'\b(habagat|southwest\s*monsoon)\b',
        ],
        'amihan': [
            r'\b(amihan|northeast\s*monsoon)\b',
        ],
        'earthquake': [
            r'\b(lindol|earthquake|seismic)\b',
        ],
        'health': [
            r'\b(health|kalusugan|virus|epidemic|pandemic|flu)\b',
        ],
        'power_outage': [
            r'\b(blackout|brownout|power\s*outage|walang\s*kuryente)\b',
        ],
        'special_holiday': [
            r'\b(special\s*holiday|holiday\s*class)\b',
        ],
    }
    
    # Signal level patterns (PSWS)
    SIGNAL_PATTERNS = [
        r'\b(PSWS|Signal)\s*#?(\d+)\b',
        r'\b(Signal\s*No\.\s*(\d+))\b',
        r'\b(public\s*(?:storm\s*)?signal\s*(?:number\s*)?(\d+))\b',
    ]
    
    @classmethod
    def get_suspension_triggers(cls) -> List[re.Pattern]:
        """Compile and return suspension trigger patterns."""
        return [re.compile(p, re.IGNORECASE) for p in cls.SUSPENSION_TRIGGERS]
    
    @classmethod
    def get_scope_patterns(cls) -> Dict[str, List[re.Pattern]]:
        """Compile and return scope patterns."""
        return {
            scope: [re.compile(p, re.IGNORECASE) for p in patterns]
            for scope, patterns in cls.SCOPE_PATTERNS.items()
        }
    
    @classmethod
    def get_type_patterns(cls) -> Dict[str, List[re.Pattern]]:
        """Compile and return type patterns."""
        return {
            stype: [re.compile(p, re.IGNORECASE) for p in patterns]
            for stype, patterns in cls.TYPE_PATTERNS.items()
        }
    
    @classmethod
    def get_reason_patterns(cls) -> Dict[str, List[re.Pattern]]:
        """Compile and return reason patterns."""
        return {
            reason: [re.compile(p, re.IGNORECASE) for p in patterns]
            for reason, patterns in cls.REASON_PATTERNS.items()
        }
    
    @classmethod
    def get_signal_patterns(cls) -> List[re.Pattern]:
        """Compile and return signal level patterns."""
        return [re.compile(p, re.IGNORECASE) for p in cls.SIGNAL_PATTERNS]


class CityMatcher:
    """
    Matches city names in text.
    
    Handles variations and common misspellings.
    """
    
    # Official NCR cities with variations
    CITIES = {
        "Quezon City": ["QC", "Quezon", "Lungsod Quezon"],
        "Manila": ["City of Manila", "Maynila", "Metro Manila"],
        "Makati": ["Makati City", "City of Makati"],
        "Taguig": ["Taguig City", "City of Taguig", "BGC"],
        "Pasig": ["Pasig City", "City of Pasig"],
        "Mandaluyong": ["Mandaluyong City", "City of Mandaluyong"],
        "San Juan": ["San Juan City", "City of San Juan"],
        "Pasay": ["Pasay City", "City of Pasay"],
        "Caloocan": ["Caloocan City", "City of Caloocan", "Kaloocan"],
        "Malabon": ["Malabon City", "City of Malabon"],
        "Navotas": ["Navotas City", "City of Navotas"],
        "Valenzuela": ["Valenzuela City", "City of Valenzuela"],
        "Marikina": ["Marikina City", "City of Marikina"],
        "Parañaque": ["Paranaque", "Parañaque City", "City of Parañaque"],
        "Las Piñas": ["Las Pinas", "Las Piñas City", "City of Las Piñas"],
        "Muntinlupa": ["Muntinlupa City", "City of Muntinlupa"],
        "Pateros": ["Pateros Municipality", "Municipality of Pateros"],
    }
    
    # Build reverse mapping (alias -> city)
    ALIAS_MAP = {}
    for city, aliases in CITIES.items():
        ALIAS_MAP[city.upper()] = city
        for alias in aliases:
            ALIAS_MAP[alias.upper()] = city
    
    @classmethod
    def find_cities(cls, text: str) -> List[str]:
        """
        Find all city mentions in text.
        
        Returns list of matched city names.
        """
        found_cities = []
        text_upper = text.upper()
        
        # Check for full city names first
        for city, aliases in cls.CITIES.items():
            if city.upper() in text_upper:
                found_cities.append(city)
            else:
                # Check aliases
                for alias in aliases:
                    if alias.upper() in text_upper:
                        found_cities.append(city)
                        break
        
        return list(set(found_cities))  # Remove duplicates
    
    @classmethod
    def is_ncr_city(cls, city: str) -> bool:
        """Check if a city is in NCR."""
        return city.upper() in cls.ALIAS_MAP or city in cls.CITIES
    
    @classmethod
    def normalize_city(cls, city: str) -> Optional[str]:
        """Normalize city name to official name."""
        return cls.ALIAS_MAP.get(city.upper(), city if city in cls.CITIES else None)


class DateParser:
    """
    Parse dates from Filipino/English text.
    
    Handles various date formats common in Philippine announcements.
    """
    
    # Month mappings
    MONTHS_EN = {
        'january': 1, 'february': 2, 'march': 3, 'april': 4,
        'may': 5, 'june': 6, 'july': 7, 'august': 8,
        'september': 9, 'october': 10, 'november': 11, 'december': 12
    }
    
    MONTHS_FIL = {
        'enero': 1, 'pebrero': 2, 'marso': 3, 'abril': 4,
        'mayo': 5, 'hunyo': 6, 'hulyo': 7, 'agosto': 8,
        'setyembre': 9, 'oktubre': 10, 'nobyembre': 11, 'disyembre': 12
    }
    
    # Date patterns
    DATE_PATTERNS = [
        # English: October 13, 2025 / Oct 13, 2025
        r'\b(January|February|March|April|May|June|July|August|September|October|November|December|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)\s+(\d{1,2}),?\s+(\d{4})\b',
        
        # Filipino: Oktubre 13, 2025
        r'\b(Enero|Pebrero|Marso|Abril|Mayo|Hunyo|Hulyo|Agosto|Setyembre|Oktubre|Nobyembre|Disyembre)\s+(\d{1,2}),?\s+(\d{4})\b',
        
        # Numeric: 10/13/2025 or 13-10-2025
        r'\b(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})\b',
        
        # Relative: tomorrow, today, next Monday
        r'\b(today|tomorrow|tonight|next\s*(?:week|Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday))\b',
    ]
    
    # Date range patterns
    DATE_RANGE_PATTERNS = [
        r'\b(from\s+)?(\w+\s+\d{1,2})\s*(?:to|until|through)\s*(\w+\s+\d{1,2})\b',
        r'\b(\d{1,2}[/\-]\d{1,2}[/\-]\d{4})\s*(?:to|until|through)\s*(\d{1,2}[/\-]\d{1,2}[/\-]\d{4})\b',
    ]
    
    def __init__(self, reference_date: Optional[date] = None):
        """
        Initialize date parser.
        
        Args:
            reference_date: Reference date for relative dates (default: today)
        """
        self.reference = reference_date or date.today()
    
    def parse_dates(self, text: str) -> List[date]:
        """
        Extract all dates from text.
        
        Returns list of parsed dates.
        """
        dates = []
        
        # Try each pattern
        for i, pattern in enumerate(self.DATE_PATTERNS):
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                parsed = self._parse_date_match(match, i)
                if parsed:
                    dates.append(parsed)
        
        return dates
    
    def parse_date_range(self, text: str) -> Tuple[Optional[date], Optional[date]]:
        """
        Extract date range from text.
        
        Returns (start_date, end_date) tuple.
        """
        for pattern in self.DATE_RANGE_PATTERNS:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                # Simplified range parsing
                start_str = match.group(2) if match.lastindex >= 2 else match.group(1)
                end_str = match.group(3) if match.lastindex >= 3 else match.group(2)
                
                # Try to parse both dates
                start = self._parse_date_string(start_str)
                end = self._parse_date_string(end_str)
                
                if start and end:
                    return (start, end)
        
        return (None, None)
    
    def _parse_date_match(self, match: re.Match, pattern_idx: int) -> Optional[date]:
        """Parse a date match based on pattern type."""
        groups = match.groups()
        
        if pattern_idx == 0:  # English month name
            month = self.MONTHS_EN.get(groups[0].lower())
            if month:
                try:
                    return date(int(groups[2]), month, int(groups[1]))
                except ValueError:
                    pass
        
        elif pattern_idx == 1:  # Filipino month name
            month = self.MONTHS_FIL.get(groups[0].lower())
            if month:
                try:
                    return date(int(groups[2]), month, int(groups[1]))
                except ValueError:
                    pass
        
        elif pattern_idx == 2:  # Numeric
            month, day, year = int(groups[0]), int(groups[1]), int(groups[2])
            # Handle MM/DD/YYYY vs DD/MM/YYYY (assume MM/DD/YYYY for PH context)
            if month > 12:
                month, day = day, month
            try:
                return date(year, month, day)
            except ValueError:
                pass
        
        elif pattern_idx == 3:  # Relative
            relative = groups[0].lower()
            if relative == 'today':
                return self.reference
            elif relative == 'tomorrow':
                from datetime import timedelta
                return self.reference + timedelta(days=1)
            # Add more relative date handling as needed
        
        return None
    
    def _parse_date_string(self, date_str: str) -> Optional[date]:
        """Parse a date string using various formats."""
        # Try common formats
        formats = [
            '%B %d, %Y',  # October 13, 2025
            '%b %d, %Y',  # Oct 13, 2025
            '%m/%d/%Y',   # 10/13/2025
            '%d/%m/%Y',   # 13/10/2025
            '%Y-%m-%d',   # 2025-10-13
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(date_str.strip(), fmt).date()
            except ValueError:
                continue
        
        return None
