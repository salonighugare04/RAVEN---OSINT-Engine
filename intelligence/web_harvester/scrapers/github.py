"""
GitHub Scraper
Extract public profile data from GitHub HTML
"""

from bs4 import BeautifulSoup
from typing import Optional, Dict
import re
import logging

logger = logging. getLogger(__name__)


class GitHubScraper:
    """Extract GitHub profile data from HTML"""
    
    def extract(self, html: str, url: str) -> Optional[Dict]:
        """
        Extract GitHub profile data
        
        Args: 
            html: HTML content
            url: Profile URL
        
        Returns: 
            Dict with profile data or None
        """
        try:
            soup = BeautifulSoup(html, 'html.parser')
            
            data = {}
            
            # Full name (in vcard)
            name_elem = soup.select_one('span[itemprop="name"]')
            if name_elem:
                data["full_name"] = name_elem.get_text(strip=True)
            
            # Bio
            bio_elem = soup.select_one('div[data-bio-text]')
            if bio_elem:
                data["bio"] = bio_elem.get_text(strip=True)
            
            # Location
            location_elem = soup.select_one('span[itemprop="homeLocation"]')
            if location_elem:
                data["location"] = location_elem.get_text(strip=True)
            
            # Website
            website_elem = soup. select_one('a[itemprop="url"]')
            if website_elem:
                data["website"] = website_elem.get('href')
            
            # Twitter
            twitter_elem = soup.select_one('a[itemprop="social"]')
            if twitter_elem and 'twitter. com' in twitter_elem.get('href', ''):
                twitter_url = twitter_elem.get('href')
                data["twitter_username"] = twitter_url.split('/')[-1]
            
            # Company
            company_elem = soup.select_one('span[itemprop="worksFor"]')
            if company_elem:
                data["company"] = company_elem.get_text(strip=True)
            
            # Avatar
            avatar_elem = soup. select_one('img[alt][src*="avatars"]')
            if avatar_elem:
                data["avatar_url"] = avatar_elem.get('src')
            
            # Followers/Following counts
            followers_elem = soup. select_one('a[href$="? tab=followers"] span')
            if followers_elem: 
                followers_text = followers_elem.get_text(strip=True)
                data["followers"] = self._parse_count(followers_text)
            
            following_elem = soup.select_one('a[href$="?tab=following"] span')
            if following_elem:
                following_text = following_elem. get_text(strip=True)
                data["following"] = self._parse_count(following_text)
            
            # Repo count
            repos_elem = soup.select_one('span[title*="repositories"]')
            if repos_elem:
                repos_text = repos_elem.get_text(strip=True)
                data["public_repos"] = self._parse_count(repos_text)
            
            # Join date (from relative time)
            join_elem = soup.select_one('relative-time')
            if join_elem: 
                data["created_at"] = join_elem.get('datetime')
            
            # Extract username from URL
            username = url.rstrip('/').split('/')[-1]
            data["username"] = username
            data["profile_url"] = url
            
            # Return only if we got meaningful data
            if len(data) > 2: # More than just username and url
                logger.info(f" Extracted {len(data)} fields from GitHub")
                return data
            else:
                logger.debug(" Insufficient GitHub data extracted")
                return None
        
        except Exception as e: 
            logger.debug(f"GitHub scraping error: {e}")
            return None
    
    def _parse_count(self, text: str) -> Optional[int]:
        """Parse follower/repo counts (handles 1.2k, 5.6M, etc.)"""
        try:
            text = text.strip().lower()
            
            # Remove commas
            text = text.replace(',', '')
            
            # Handle k/m suffixes
            if 'k' in text:
                number = float(text.replace('k', ''))
                return int(number * 1000)
            elif 'm' in text:
                number = float(text.replace('m', ''))
                return int(number * 1000000)
            else:
                return int(float(text))
        except: 
            return None