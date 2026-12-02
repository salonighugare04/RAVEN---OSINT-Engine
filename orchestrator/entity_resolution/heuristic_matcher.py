"""
Heuristic Entity Matching - Fast, rule-based deduplication
"""
import logging
from typing import List, Dict, Set, Tuple
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class HeuristicMatcher:
    """Fast rule-based profile matching"""
    
    def __init__(self):
        self.matches: List[Set[int]] = [] # Groups of matching profile indices
    
    def match_profiles(self, profiles: List[Dict]) -> List[Set[int]]:
        """
        Find matching profiles using heuristic rules
        
        Returns: List of sets, each set contains indices of matching profiles
        
        Example:
        Input: [GitHub profile, GitHub gist, LinkedIn]
        Output: [{0, 1}, {2}] # GitHub profiles together, LinkedIn separate
        """
        self.matches = []
        
        if not profiles:
            return self.matches
        
        # Track which profiles are already matched
        matched = set()
        
        for i, profile in enumerate(profiles):
            if i in matched:
                continue
            
            # Start new group with this profile
            group = {i}
            
            # Find all profiles that match this one
            for j in range(i + 1, len(profiles)):
                if j in matched:
                    continue
                
                if self._profiles_match(profiles[i], profiles[j]):
                    group.add(j)
                    matched.add(j)
            
            self.matches.append(group)
            matched.add(i)
        
        logger.info(f" Heuristic: Found {len(self.matches)} groups from {len(profiles)} profiles")
        return self.matches
    
    def _profiles_match(self, p1: Dict, p2: Dict) -> bool:
        """Check if two profiles match using heuristic rules"""
        
        # Rule 1: Same URL → Definite match
        if self._url_match(p1, p2):
            logger.debug(f" Rule 1 (URL): {p1.get('platform')} = {p2.get('platform')}")
            return True
        
        # Rule 2: Same platform + same username → Likely match
        if self._platform_username_match(p1, p2):
            logger.debug(f" Rule 2 (Platform+Username): {p1.get('username')} = {p2.get('username')}")
            return True
        
        # Rule 3: GitHub variants (github, gist, github pages)
        if self._github_variant_match(p1, p2):
            logger.debug(f" Rule 3 (GitHub variant)")
            return True
        
        # Rule 4: Email exact match
        if self._email_match(p1, p2):
            logger.debug(f" Rule 4 (Email)")
            return True
        
        # Rule 5: Real name exact match (strict)
        if self._realname_exact_match(p1, p2):
            logger.debug(f" Rule 5 (Real name exact)")
            return True
        
        return False
    
    def _url_match(self, p1: Dict, p2: Dict) -> bool:
        """Rule 1: Exact URL match"""
        url1 = (p1.get("url") or "").lower().strip() # Handle None
        url2 = (p2.get("url") or "").lower().strip() # Handle None
        
        if not url1 or not url2:
            return False
        
        url1 = url1.rstrip("/")
        url2 = url2.rstrip("/")
        
        return url1 == url2
    
    def _platform_username_match(self, p1: Dict, p2: Dict) -> bool:
        """Rule 2: Same platform + same username"""
        platform1 = (p1.get("platform") or "").lower().strip() # 
        platform2 = (p2.get("platform") or "").lower().strip() # 
        
        username1 = (p1.get("username") or "").lower().strip() # 
        username2 = (p2.get("username") or "").lower().strip() # 
        
        if not all([platform1, platform2, username1, username2]):
            return False
        
        return (platform1 == platform2 and username1 == username2)
    
    def _github_variant_match(self, p1: Dict, p2: Dict) -> bool:
        """Rule 3: GitHub variants"""
        plat1 = (p1.get("platform") or "").lower() # 
        plat2 = (p2.get("platform") or "").lower() # 
        
        github_variants = ["github", "githubgist", "github gist", "github pages"]
        
        is_github1 = any(v in plat1.replace(" ", "").replace("-", "") for v in github_variants)
        is_github2 = any(v in plat2.replace(" ", "").replace("-", "") for v in github_variants)
        
        if not (is_github1 and is_github2):
            return False
        
        username1 = (p1.get("username") or "").lower().strip() # 
        username2 = (p2.get("username") or "").lower().strip() # 
        
        return username1 == username2 and username1 != ""
    
    def _email_match(self, p1: Dict, p2: Dict) -> bool:
        """Rule 4: Exact email match"""
        email1 = (p1.get("email") or "").lower().strip() # Handle None
        email2 = (p2.get("email") or "").lower().strip() # Handle None
        
        if not email1 or not email2:
            return False
        
        return email1 == email2
    
    def _realname_exact_match(self, p1: Dict, p2: Dict) -> bool:
        """Rule 5: Real name exact match"""
        name1 = (p1.get("full_name") or "").lower().strip() # 
        name2 = (p2.get("full_name") or "").lower().strip() # 
        
        if len(name1) < 5 or len(name2) < 5:
            return False
        
        if not name1 or not name2:
            return False
        
        return name1 == name2


def apply_heuristic_matching(profiles: List[Dict]) -> List[Set[int]]:
    """Convenience function"""
    matcher = HeuristicMatcher()
    return matcher.match_profiles(profiles)