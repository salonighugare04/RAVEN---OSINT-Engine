"""
Data Extractor
Extract maximum information from tool outputs
"""

from typing import Dict, Any, Optional, List
import logging
import re

logger = logging.getLogger(__name__)


class ProfileDataExtractor:
    """Extract rich data from tool outputs"""
    
    @staticmethod
    def extract_github_data(raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Extract comprehensive GitHub profile data
        
        Args: 
            raw_data: Raw output from Sherlock/Maigret GitHub result
        
        Returns:
            Enriched profile data
        """
        ids = raw_data.get("ids", {})
        
        return {
            # Identity
            "full_name": ids.get("fullname"),
            "username": ids.get("username") or raw_data.get("username"),
            "email": ids.get("email"),
            "bio": ids.get("bio"),
            "company": ids.get("is_company"),
            "blog": ids.get("blog"),
            "twitter_username": ids.get("twitter_username"),
            
            # Location
            "location": ids.get("location"),
            
            # Stats
            "followers": ProfileDataExtractor._parse_int(ids.get("follower_count")),
            "following": ProfileDataExtractor._parse_int(ids.get("following_count")),
            "public_repos": ProfileDataExtractor._parse_int(ids.get("public_repos_count")),
            "public_gists": ProfileDataExtractor._parse_int(ids.get("public_gists_count")),
            
            # Dates
            "created_at":  ids.get("created_at"),
            "updated_at": ids.get("updated_at"),
            
            # Profile
            "avatar_url": ids. get("image"),
            "profile_url": raw_data.get("url"),
            "uid": ids.get("uid"),
            
            # Verification
            "verified": True if ids.get("uid") else False,
            "data_source": raw_data.get("tool", "unknown")
        }
    
    @staticmethod
    def extract_docker_hub_data(raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract Docker Hub data"""
        ids = raw_data.get("ids", {})
        
        return {
            "full_name": ids.get("full_name"),
            "username":  ids.get("username") or raw_data.get("username"),
            "uid": ids.get("uid"),
            "type": ids.get("type"),  # User/Org
            "gravatar_url": ids.get("gravatar_url"),
            "gravatar_username": ids.get("gravatar_username"),
            "profile_url": raw_data.get("url"),
            "verified": True if ids.get("uid") else False,
            "data_source": raw_data.get("tool", "unknown")
        }
    
    @staticmethod
    def extract_google_account_data(raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract Google account data from GHunt"""
        # GHunt returns data in 'metadata' or direct fields
        metadata = raw_data.get("metadata", {})
        
        return {
            "email": metadata.get("email") or raw_data.get("email"),
            "gaia_id": metadata.get("gaia_id"),
            "full_name": metadata.get("name"),
            "avatar_url": metadata.get("profile_photo_url"),
            "last_profile_edit": metadata.get("last_edit"),
            "user_type": metadata.get("user_type"),
            "entity_type": metadata.get("entity_type"),
            "is_enterprise": metadata.get("is_enterprise", False),
            "has_play_games": metadata.get("has_play_games", False),
            "profile_url": raw_data.get("url"),
            "verified": True if metadata.get("gaia_id") else False,
            "data_source": "GHunt"
        }
    
    @staticmethod
    def extract_generic_data(raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract data from any platform (best effort)"""
        ids = raw_data.get("ids", {})
        
        # Try to extract common fields
        extracted = {
            "username": raw_data.get("username"),
            "profile_url": raw_data.get("url"),
            "platform": raw_data.get("platform"),
            "data_source": raw_data.get("tool", "unknown"),
            "verified": bool(ids),
        }
        
        # Try common field names
        common_fields = [
            "full_name", "fullname", "name",
            "bio", "description", "about",
            "location", "city", "country",
            "email", "website", "blog",
            "followers", "following", "connections",
            "created_at", "joined", "registered",
            "avatar", "avatar_url", "image", "photo",
            "uid", "id", "user_id"
        ]
        
        for field in common_fields:
            value = ids.get(field)
            if value:
                # Normalize field names
                normalized_field = field.replace("_url", "").replace("_at", "")
                extracted[normalized_field] = value
        
        return extracted
    
    @staticmethod
    def extract_all(raw_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Smart extraction based on platform
        
        Args: 
            raw_data: Raw profile data from any tool
        
        Returns:
            Enriched data dictionary
        """
        platform = raw_data.get("platform", "").lower()
        
        # Platform-specific extractors
        if "github" in platform and "gist" not in platform:
            return ProfileDataExtractor.extract_github_data(raw_data)
        elif "docker" in platform: 
            return ProfileDataExtractor. extract_docker_hub_data(raw_data)
        elif "google" in platform or raw_data.get("tool") == "GHunt":
            return ProfileDataExtractor.extract_google_account_data(raw_data)
        else:
            return ProfileDataExtractor.extract_generic_data(raw_data)
    
    @staticmethod
    def _parse_int(value: Any) -> Optional[int]:
        """Safely parse integer from any type"""
        if value is None:
            return None
        try:
            if isinstance(value, str):
                # Remove commas, spaces
                value = re.sub(r'[,\s]', '', value)
            return int(value)
        except (ValueError, TypeError):
            return None