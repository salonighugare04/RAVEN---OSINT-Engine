"""
ScrapingBee Client
Tier 2: ScrapingBee API (handles JS-rendered pages)
"""

import requests
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class ScrapingBeeClient:
    """ScrapingBee API client for JS-rendered pages"""
    
    def __init__(self, api_key: str, timeout: int = 15):
        self.api_key = api_key
        self. timeout = timeout
        self.base_url = "https://app.scrapingbee.com/api/v1/"
    
    def fetch(self, url: str, render_js: bool = True) -> Optional[str]:
        """
        Fetch HTML via ScrapingBee
        
        Args:
            url: URL to fetch
            render_js: Whether to render JavaScript
        
        Returns:
            HTML string or None if failed
        """
        try:
            params = {
                "api_key": self.api_key,
                "url": url,
                "render_js": "true" if render_js else "false",
                "premium_proxy": "false",  # Use true if needed
                "country_code": ""  # Leave empty for default
            }
            
            response = requests.get(
                self.base_url,
                params=params,
                timeout=self.timeout
            )
            
            if response.status_code == 200:
                logger.debug(f"ScrapingBee success for {url}")
                return response.text
            else:
                logger.warning(f"ScrapingBee HTTP {response.status_code} for {url}")
                return None
        
        except requests.Timeout:
            logger.warning(f"ScrapingBee timeout for {url}")
            return None
        
        except requests. RequestException as e:
            logger.warning(f"ScrapingBee request failed for {url}: {e}")
            return None