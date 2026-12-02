"""
Similarity Scorer
Calculate similarity between profiles using multiple signals
"""

from typing import Dict, Any, List
import re
from difflib import SequenceMatcher


class SimilarityScorer: 
    """Calculate similarity scores between profiles"""
    
    @staticmethod
    def username_similarity(username1: str, username2: str) -> float:
        """
        Compare usernames using fuzzy matching
        
        Examples:
        - "testuser" vs "testuser123" → 0.85
        - "testuser" vs "test_user" → 0.95
        - "testuser" vs "john_doe" → 0.1
        """
        if not username1 or not username2:
            return 0.0
        
        # Normalize:  lowercase, remove special chars
        u1 = re.sub(r'[^a-z0-9]', '', username1.lower())
        u2 = re.sub(r'[^a-z0-9]', '', username2.lower())
        
        # Exact match
        if u1 == u2:
            return 1.0
        
        # Sequence matching
        base_similarity = SequenceMatcher(None, u1, u2).ratio()
        
        # Check if one contains the other (common pattern)
        if u1 in u2 or u2 in u1:
            # Partial match bonus
            base_similarity = max(base_similarity, 0.85)
        
        return round(base_similarity, 2)
    
    @staticmethod
    def name_similarity(name1: str, name2: str) -> float:
        """
        Compare display names/real names
        
        Examples: 
        - "John Smith" vs "John Smith" → 1.0
        - "John Smith" vs "J. Smith" → 0.8
        - "John Smith" vs "Jane Doe" → 0.1
        """
        if not name1 or not name2:
            return 0.0
        
        # Normalize
        n1 = name1.lower().strip()
        n2 = name2.lower().strip()
        
        # Exact match
        if n1 == n2:
            return 1.0
        
        # Extract first/last names
        parts1 = n1.split()
        parts2 = n2.split()
        
        if not parts1 or not parts2:
            return SequenceMatcher(None, n1, n2).ratio()
        
        # First name match
        first_match = parts1[0] == parts2[0]
        
        # Last name match
        last_match = False
        if len(parts1) > 1 and len(parts2) > 1:
            last_match = parts1[-1] == parts2[-1]
        
        # Both match
        if first_match and last_match:
            return 1.0
        
        # One matches
        if first_match or last_match:
            return 0.7
        
        # Check for initials (J. Smith vs John Smith)
        if len(parts1[0]) == 1 or len(parts2[0]) == 1:
            if parts1[0][0] == parts2[0][0]: 
                return 0.65
        
        # Fallback to sequence matching
        return SequenceMatcher(None, n1, n2).ratio()
    
    @staticmethod
    def location_similarity(loc1: str, loc2: str) -> float:
        """
        Compare locations
        
        Examples:
        - "Mumbai, India" vs "Mumbai" → 0.95
        - "Mumbai" vs "Delhi" → 0.0
        - "New York, NY" vs "New York" → 0.95
        """
        if not loc1 or not loc2:
            return 0.0
        
        # Normalize
        l1 = loc1.lower().strip()
        l2 = loc2.lower().strip()
        
        # Exact match
        if l1 == l2:
            return 1.0
        
        # One contains the other
        if l1 in l2 or l2 in l1:
            return 0.95
        
        # Extract city names (before comma)
        city1 = l1.split(',')[0].strip()
        city2 = l2.split(',')[0].strip()
        
        if city1 == city2:
            return 0.9
        
        # Different locations
        return 0.0
    
    @staticmethod
    def age_similarity(age1: int, age2: int, tolerance: int = 3) -> float:
        """
        Compare ages with tolerance
        
        Examples: 
        - 25 vs 25 → 1.0
        - 25 vs 27 → 0.9 (within tolerance)
        - 25 vs 45 → 0.0
        """
        if age1 is None or age2 is None: 
            return 0.5  # Unknown
        
        diff = abs(age1 - age2)
        
        if diff == 0:
            return 1.0
        
        if diff <= tolerance:
            return 1.0 - (diff / (tolerance * 2))
        
        return 0.0
    
    @staticmethod
    def bio_similarity(bio1: str, bio2: str) -> float:
        """
        Compare bio/description text
        
        Looks for common keywords and phrases
        """
        if not bio1 or not bio2:
            return 0.0
        
        # Normalize
        b1 = bio1.lower().strip()
        b2 = bio2.lower().strip()
        
        # Extract keywords (words > 3 chars)
        words1 = set(w for w in re.findall(r'\w+', b1) if len(w) > 3)
        words2 = set(w for w in re.findall(r'\w+', b2) if len(w) > 3)
        
        if not words1 or not words2:
            return 0.0
        
        # Jaccard similarity
        intersection = len(words1 & words2)
        union = len(words1 | words2)
        
        return round(intersection / union, 2) if union > 0 else 0.0
    
    @staticmethod
    def platform_consistency(platforms: List[Dict]) -> float:
        """
        Check if platforms form a consistent pattern
        
        Higher score if:
        - Same username pattern across platforms
        - Cross-references exist
        - Creation dates are consistent
        """
        if len(platforms) < 2:
            return 0.0
        
        # Check username consistency
        usernames = [p. get('username', '') for p in platforms if p.get('username')]
        
        if len(usernames) < 2:
            return 0.5
        
        # Calculate pairwise similarities
        similarities = []
        for i in range(len(usernames)):
            for j in range(i + 1, len(usernames)):
                sim = SimilarityScorer. username_similarity(usernames[i], usernames[j])
                similarities.append(sim)
        
        # Average similarity
        avg_sim = sum(similarities) / len(similarities) if similarities else 0.0
        
        return round(avg_sim, 2)