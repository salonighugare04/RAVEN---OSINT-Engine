"""
Simple HTTP Client
Tier 1: requests + BeautifulSoup (fast, free)
"""

import requests
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class SimpleHTTPClient:
    """Simple HTTP client with requests + BeautifulSoup"""
    
    def __init__(self, timeout: int = 5, user_agent: str = "RAVEN-OSINT-Scanner/1.0"):
        self.timeout = timeout
        self. headers = {
            "User-Agent": user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language":  "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate",
            "DNT": "1",
            "Connection": "keep-alive",
            "Upgrade-Insecure-Requests": "1"
        }
    
    def fetch(self, url: str) -> Optional[str]:
        """
        Fetch HTML from URL
        
        Args: 
            url: URL to fetch
        
        Returns:
            HTML string or None if failed
        """
        try:
            response = requests. get(
                url,
                headers=self.headers,
                timeout=self.timeout,
                allow_redirects=True
            )
            
            if response.status_code == 200:
                return response.text
            else:
                logger.debug(f"HTTP {response.status_code} for {url}")
                return None
        
        except requests. Timeout:
            logger.debug(f"Timeout fetching {url}")
            return None
        
        except requests.RequestException as e:
            logger.debug(f"Request failed for {url}: {e}")
            return None