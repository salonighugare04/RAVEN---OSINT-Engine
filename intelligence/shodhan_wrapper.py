"""
Shodhan API wrapper for breach/credential enrichment
"""

import logging
import os
import requests
from typing import Optional, Dict, List

logger = logging.getLogger(__name__)

class ShodanClient:
    """Query Shodhan for email breach/compromise data"""
    
    BASE_URL = "https://api.shodan.io"
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("SHODHAN_API_KEY")
        
        if not self.api_key:
            logger.warning(" No Shodhan API key provided - breach lookup disabled")
            self.enabled = False
        else:
            logger.info(" Shodhan client initialized")
            self.enabled = True
    
    def search_email(self, email: str) -> Optional[Dict]:
        """Search for email in breach databases"""
        
        if not self.enabled:
            return None
        
        try:
            url = f"{self.BASE_URL}/shodan/query"
            params = {
                "query": f"email:{email}",
                "key": self.api_key
            }
            
            logger.debug(f" Searching Shodhan for: {email}")
            
            response = requests.get(url, params=params, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f" Shodhan found data for {email}")
                return {
                    "email": email,
                    "breaches": data.get("matches", []),
                    "total_breaches": len(data.get("matches", []))
                }
            else:
                logger.warning(f" Shodhan returned {response.status_code}")
                return None
        
        except requests.Timeout:
            logger.warning(f" Shodhan timeout for {email}")
            return None
        except Exception as e:
            logger.error(f" Shodhan error: {e}")
            return None
    
    def search_username(self, username: str) -> Optional[Dict]:
        """Search for username in breach databases"""
        
        if not self.enabled:
            return None
        
        try:
            url = f"{self.BASE_URL}/shodan/query"
            params = {
                "query": f"username:{username}",
                "key": self.api_key
            }
            
            logger.debug(f" Searching Shodhan for: {username}")
            
            response = requests.get(url, params=params, timeout=5)
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f" Shodhan found data for {username}")
                return {
                    "username": username,
                    "breaches": data.get("matches", []),
                    "total_breaches": len(data.get("matches", []))
                }
            else:
                return None
        
        except Exception as e:
            logger.error(f" Shodhan error: {e}")
            return None