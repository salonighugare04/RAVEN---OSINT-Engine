"""OP.GG Profile Extractor"""

from typing import Dict, Any, Optional
from bs4 import BeautifulSoup
import re


def extract_opgg_profile(html: str, url: str) -> Dict[str, Any]:
    """
    Extract profile data from OP.GG
    
    Args:
        html: Page HTML
        url: Profile URL
        
    Returns:
        Extracted data
    """
    soup = BeautifulSoup(html, 'html.parser')
    data = {}
    
    # Summoner name
    summoner_tag = soup.find('h1', class_='summoner-name')
    if summoner_tag: 
        data['full_name'] = summoner_tag.text.strip()
    
    # Rank/tier
    tier_tag = soup.find('div', class_='tier')
    if tier_tag:
        data['rank'] = tier_tag. text.strip()
    
    # Win rate
    winrate_tag = soup.find('span', class_='winrate')
    if winrate_tag: 
        data['win_rate'] = winrate_tag.text.strip()
    
    # Champion stats
    champions = soup.find_all('div', class_='champion-box')
    if champions:
        data['top_champions'] = [
            c.find('span', class_='champion-name').text.strip() 
            for c in champions[: 3]
        ]
    
    return data