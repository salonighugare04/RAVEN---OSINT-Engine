"""
Web Harvester - Profile enrichment via web scraping
Uses ScrapingBee for JavaScript rendering
"""

import logging
from typing import Optional, Dict, List, Any
import requests
from bs4 import BeautifulSoup
from .scrapingbee_client import ScrapingBeeClient

logger = logging.getLogger(__name__)


class WebHarvester:
    """
    Web harvesting with ScrapingBee integration.
    
    Fallback: If ScrapingBee fails, tries direct HTTP.
    """
    
    def __init__(
        self,
        scrapingbee_api_key: Optional[str] = None,
        tier1_timeout: int = 10,
        tier2_timeout: int = 20,
        rate_limit: int = 1,
        max_retries: int = 3,
        user_agent: str = "Mozilla/5.0"
    ):
        self.scrapingbee_api_key = scrapingbee_api_key
        self.tier1_timeout = tier1_timeout
        self.tier2_timeout = tier2_timeout
        self.rate_limit = rate_limit
        self.max_retries = max_retries
        self.user_agent = user_agent
        
        # Initialize ScrapingBee if key provided
        self.scrapingbee = None
        if scrapingbee_api_key:
            try:
                self.scrapingbee = ScrapingBeeClient(scrapingbee_api_key)
                logger.info(" ScrapingBee client ready")
            except Exception as e:
                logger.warning(f" ScrapingBee initialization failed: {e}")
        else:
            logger.warning(" No ScrapingBee API key - will use direct HTTP only")
        
        # Stats
        self.stats = {
            "tier1_success": 0,
            "tier1_failures": 0,
            "tier2_success": 0,
            "tier2_failures": 0,
            "tier3_fallback": 0,
            "scrapingbee_credits_used": 0,
            "total_enriched": 0,
            "total_attempted": 0
        }
        
        logger.info(" WebHarvester initialized")
    
    def enrich_profiles(self, profiles: List[Dict]) -> List[Dict]:
        """Enrich multiple profiles"""
        
        enriched = []
        for profile in profiles:
            try:
                enriched_profile = self._enrich_single(profile)
                enriched.append(enriched_profile)
                self.stats["total_attempted"] += 1
            except Exception as e:
                logger.warning(f"Error enriching {profile.get('platform')}: {e}")
                enriched.append(profile)
        
        return enriched
    
    def _enrich_single(self, profile: Dict) -> Dict:
        """Enrich a single profile with tier fallback"""
        
        url = profile.get("url")
        if not url:
            return profile
        
        platform = profile.get("platform", "Unknown")
        logger.info(f" Enriching: {platform}")
        
        # Try ScrapingBee first (Tier 2)
        if self.scrapingbee:
            logger.debug(f" → Trying ScrapingBee (JS rendering)")
            result = self._tier2_scrapingbee(url)
            if result:
                profile.update(result)
                profile["enriched"] = True
                profile["enrichment_method"] = "scrapingbee"
                self.stats["tier2_success"] += 1
                self.stats["scrapingbee_credits_used"] += 1
                self.stats["total_enriched"] += 1
                logger.info(f" ScrapingBee success")
                return profile
            
            self.stats["tier2_failures"] += 1
            logger.warning(f" ScrapingBee failed")
        
        # Fallback to direct HTTP (Tier 1)
        logger.debug(f" → Trying direct HTTP (no JS)")
        result = self._tier1_direct_http(url)
        if result:
            profile.update(result)
            profile["enriched"] = True
            profile["enrichment_method"] = "direct_http"
            self.stats["tier1_success"] += 1
            self.stats["total_enriched"] += 1
            logger.info(f" Direct HTTP success")
            return profile
        
        self.stats["tier1_failures"] += 1
        logger.warning(f" Direct HTTP failed")
        
        # Mark as not enriched
        profile["enriched"] = False
        profile["enrichment_method"] = "none"
        
        return profile
    
    def _tier2_scrapingbee(self, url: str) -> Optional[Dict]:
        """Tier 2: ScrapingBee with JS rendering"""
        
        try:
            response = self.scrapingbee.scrape(url, render_js=True)
            
            if response and response.get("status") == "success":
                # Extract metadata from HTML
                html = response.get("content", "")
                metadata = self.scrapingbee.extract_metadata(html)
                
                return {
                    "bio": metadata.get("description"),
                    "full_name": metadata.get("title"),
                    "avatar_url": metadata.get("image"),
                }
            
            return None
        
        except Exception as e:
            logger.debug(f"ScrapingBee error: {e}")
            return None
    
    def _tier1_direct_http(self, url: str) -> Optional[Dict]:
        """Tier 1: Direct HTTP (no JS rendering)"""
        
        try:
            headers = {"User-Agent": self.user_agent}
            response = requests.get(
                url,
                headers=headers,
                timeout=self.tier1_timeout,
                verify=False
            )
            response.raise_for_status()
            
            soup = BeautifulSoup(response.text, "html.parser")
            
            # Extract OG tags
            enrichment = {}
            
            og_description = soup.find("meta", property="og:description")
            if og_description:
                enrichment["bio"] = og_description.get("content")
            
            og_title = soup.find("meta", property="og:title")
            if og_title:
                enrichment["full_name"] = og_title.get("content")
            
            og_image = soup.find("meta", property="og:image")
            if og_image:
                enrichment["avatar_url"] = og_image.get("content")
            
            return enrichment if enrichment else None
        
        except Exception as e:
            logger.debug(f"Direct HTTP error: {e}")
            return None
    
    def get_stats(self) -> Dict:
        """Get enrichment statistics"""
        return self.stats.copy()