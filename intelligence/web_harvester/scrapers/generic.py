"""
Generic Scraper
Fallback scraper for unknown platforms
Uses common patterns to extract data
"""

from bs4 import BeautifulSoup
from typing import Optional, Dict
import re
import logging

logger = logging. getLogger(__name__)


class GenericScraper:
    """Generic fallback scraper for any platform"""
    
    def extract(self, html: str, url: str) -> Optional[Dict]:
        """
        Extract data using common patterns
        
        Args: 
            html: HTML content
            url: Profile URL
        
        Returns:
            Dict with profile data or None
        """
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            data = {}
            
            # Try to find name
            name = self._find_name(soup)
            if name:
                data["full_name"] = name
            
            # Try to find bio
            bio = self._find_bio(soup)
            if bio: 
                data["bio"] = bio
            
            # Try to find location
            location = self._find_location(soup)
            if location:
                data["location"] = location
            
            # Try to find avatar
            avatar = self._find_avatar(soup)
            if avatar:
                data["avatar_url"] = avatar
            
            if not data:
                main_content = soup.find('main') or soup.find('body') or soup.find('article')
                if main_content:
                    text= main_content.get_text(separator=' ', strip=True)[:1000]
                    if text and len(text) > 50:
                        data["bio"] = text

                        
            # Try to find links
            links = self._find_links(soup, url)
            if links: 
                data["other_links"] = links
            
            data["profile_url"] = url
            
            if len(data) > 1:
                logger.info(f" Extracted {len(data)} fields generically")
                return data
            else:
                logger.debug(" No generic data extracted")
                return None
        
        except Exception as e:
            logger.debug(f"Generic scraping error: {e}")
            return None
    
    def _find_name(self, soup: BeautifulSoup) -> Optional[str]:
        """Find name using common selectors"""
        selectors = [
            'h1. name', 'h1.username', 'h1.profile-name',
            '.full-name', '.display-name', '[itemprop="name"]',
            'meta[property="og:title"]', 'meta[name="author"]'
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                if elem.name == 'meta':
                    return elem.get('content', '').strip()
                else:
                    text = elem.get_text(strip=True)
                    if text and len(text) < 100: # Sanity check
                        return text
        
        return None
    
    def _find_bio(self, soup: BeautifulSoup) -> Optional[str]:
        """Find bio using common selectors"""
        selectors = [
            '.bio', '.about', '.description', '.profile-bio',
            '[itemprop="description"]', 'meta[property="og:description"]',
            'meta[name="description"]'
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                if elem.name == 'meta': 
                    content = elem.get('content', '').strip()
                    if content and len(content) > 10:
                        return content
                else:
                    text = elem.get_text(strip=True)
                    if text and 10 < len(text) < 500:
                        return text
        
        return None
    
    def _find_location(self, soup: BeautifulSoup) -> Optional[str]:
        """Find location using common patterns"""
        selectors = [
            '.location', '[itemprop="homeLocation"]',
            '[itemprop="address"]', '.user-location',
            'span[data-location]'
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                text = elem.get_text(strip=True)
                if text and len(text) < 100:
                    return text
        
        return None
    
    def _find_avatar(self, soup: BeautifulSoup) -> Optional[str]:
        """Find avatar image URL"""
        selectors = [
            'img. avatar', 'img. profile-pic', 'img. profile-image',
            '[itemprop="image"]', 'meta[property="og:image"]'
        ]
        
        for selector in selectors:
            elem = soup.select_one(selector)
            if elem:
                if elem.name == 'meta':
                    return elem.get('content')
                else:
                    src = elem.get('src')
                    if src and ('avatar' in src or 'profile' in src):
                        return src
        
        return None
    
    def _find_links(self, soup: BeautifulSoup, base_url: str) -> list:
        """Find external links (website, social media)"""
        links = []
        
        # Look for common link containers
        link_containers = soup.select('.links, .social-links, .external-links')
        
        for container in link_containers: 
            for a in container.select('a[href]'):
                href = a.get('href', '')
                # Filter out self-links
                if href. startswith('http') and base_url not in href:
                    links.append(href)
        
        return links[: 5] # Limit to 5 links