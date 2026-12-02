"""
ScrapingBee API client using official library
"""

import logging
from typing import Optional, Dict, Any
from scrapingbee import ScrapingBeeClient as SBClient
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class ScrapingBeeClient:
    """Wrapper around official ScrapingBee library"""
    
    def __init__(self, api_key: str):
        """
        Initialize with API key.
        
        Args:
            api_key: ScrapingBee API key
        """
        if not api_key:
            raise ValueError("ScrapingBee API key is required")
        
        self.client = SBClient(api_key=api_key)
        self.api_key = api_key
        logger.info(" ScrapingBeeClient initialized")
    
    def scrape(
        self,
        url: str,
        render_js: bool = True,
        timeout: int = 20
    ) -> Optional[Dict[str, Any]]:
        """
        Scrape a URL using ScrapingBee.
        
        Args:
            url: URL to scrape
            render_js: Whether to render JavaScript
            timeout: Request timeout in seconds
        
        Returns:
            Dict with status, content, or None if failed
        """
        try:
            logger.debug(f" Scraping with ScrapingBee: {url}")
            
            # Make request with official library
            response = self.client.get(
                url,
                params={
                    "render_js": render_js,
                    "wait": 2000 if render_js else 0, # Wait 2s for JS to render
                }
            )
            
            # Check response
            if response.status_code == 200:
                logger.info(f" Successfully scraped: {url}")
                return {
                    "status": "success",
                    "status_code": response.status_code,
                    "content": response.content,
                    "url": url
                }
            else:
                logger.warning(
                    f" ScrapingBee returned {response.status_code} for {url}"
                )
                logger.debug(f"Response: {response.content[:200]}")
                return None
        
        except Exception as e:
            logger.error(f" ScrapingBee error for {url}: {e}")
            return None
    
    def extract_metadata(self, html_content: str) -> Dict[str, Any]:
        """
        Extract metadata from HTML content.
        
        Args:
            html_content: HTML string
        
        Returns:
            Dict with extracted metadata
        """
        try:
            soup = BeautifulSoup(html_content, "html.parser")
            
            metadata = {
                "title": None,
                "description": None,
                "image": None,
                "author": None,
            }
            
            # Extract OG tags
            og_title = soup.find("meta", property="og:title")
            if og_title:
                metadata["title"] = og_title.get("content")
            
            og_description = soup.find("meta", property="og:description")
            if og_description:
                metadata["description"] = og_description.get("content")
            
            og_image = soup.find("meta", property="og:image")
            if og_image:
                metadata["image"] = og_image.get("content")
            
            # Fallback to standard meta tags
            if not metadata["title"]:
                title_tag = soup.find("title")
                if title_tag:
                    metadata["title"] = title_tag.string
            
            if not metadata["description"]:
                desc_tag = soup.find("meta", attrs={"name": "description"})
                if desc_tag:
                    metadata["description"] = desc_tag.get("content")
            
            # Filter None values
            return {k: v for k, v in metadata.items() if v}
        
        except Exception as e:
            logger.error(f"Error extracting metadata: {e}")
            return {}