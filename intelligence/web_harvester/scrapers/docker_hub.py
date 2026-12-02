"""
Docker Hub Scraper
Extract public profile data from Docker Hub HTML
"""

from bs4 import BeautifulSoup
from typing import Optional, Dict
import logging

logger = logging.getLogger(__name__)


class DockerHubScraper:
    """Extract Docker Hub profile data from HTML"""
    
    def extract(self, html: str, url: str) -> Optional[Dict]:
        """
        Extract Docker Hub profile data
        
        Args: 
            html: HTML content
            url: Profile URL
        
        Returns:
            Dict with profile data or None
        """
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            data = {}
            
            # Full name
            name_elem = soup.select_one('h1, . profile-name, .username')
            if name_elem: 
                data["full_name"] = name_elem.get_text(strip=True)
            
            # Bio/Company
            bio_elem = soup. select_one('.profile-description, .bio, .company')
            if bio_elem:
                data["bio"] = bio_elem.get_text(strip=True)
            
            # Location
            location_elem = soup.select_one('. location, [data-test="location"]')
            if location_elem:
                data["location"] = location_elem.get_text(strip=True)
            
            # Website
            website_elem = soup.select_one('a[href*="http"]')
            if website_elem:
                href = website_elem.get('href')
                if 'docker.com' not in href: # Exclude self-links
                    data["website"] = href
            
            # Repository count
            repos_elem = soup.select_one('.repository-count, [data-test="repo-count"]')
            if repos_elem:
                repos_text = repos_elem.get_text(strip=True)
                try:
                    data["public_repos"] = int(''.join(filter(str.isdigit, repos_text)))
                except:
                    pass
            
            # Avatar
            avatar_elem = soup. select_one('img[src*="gravatar"], img. avatar')
            if avatar_elem:
                data["avatar_url"] = avatar_elem.get('src')
            
            # Extract username from URL
            username = url.rstrip('/').split('/')[-1]
            data["username"] = username
            data["profile_url"] = url
            
            if len(data) > 2:
                logger.info(f" Extracted {len(data)} fields from Docker Hub")
                return data
            else:
                logger.debug(" Insufficient Docker Hub data extracted")
                return None
        
        except Exception as e: 
            logger.debug(f"Docker Hub scraping error: {e}")
            return None