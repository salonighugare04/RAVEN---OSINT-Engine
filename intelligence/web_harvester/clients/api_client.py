"""
API Client
Tier 3: Direct API calls (fastest, most reliable)
"""

import requests
from typing import Optional, Dict
import logging

logger = logging.getLogger(__name__)


class APIClient:
    """Direct API client for platforms with public APIs"""
    
    def __init__(self, timeout: int = 5):
        self.timeout = timeout
    
    def fetch_github(self, username: str) -> Optional[Dict]:
        """
        Fetch GitHub profile via API
        
        Args: 
            username: GitHub username
        
        Returns:
            Dict with profile data or None
        """
        try:
            url = f"https://api.github.com/users/{username}"
            headers = {
                "Accept": "application/vnd.github.v3+json",
                "User-Agent": "RAVEN-OSINT-Scanner"
            }
            
            response = requests.get(url, headers=headers, timeout=self.timeout)
            
            if response. status_code == 200:
                data = response.json()
                
                return {
                    "full_name": data. get("name"),
                    "bio": data. get("bio"),
                    "location": data.get("location"),
                    "email": data.get("email"),
                    "blog": data.get("blog"),
                    "twitter_username": data.get("twitter_username"),
                    "company": data.get("company"),
                    "followers": data.get("followers"),
                    "following": data.get("following"),
                    "public_repos": data.get("public_repos"),
                    "public_gists": data.get("public_gists"),
                    "created_at": data.get("created_at"),
                    "updated_at": data.get("updated_at"),
                    "avatar_url": data.get("avatar_url"),
                    "uid": str(data.get("id")),
                    "verified": True,
                    "data_source": "github_api"
                }
            else:
                logger.debug(f"GitHub API returned {response.status_code}")
                return None
        
        except Exception as e:
            logger.debug(f"GitHub API error: {e}")
            return None