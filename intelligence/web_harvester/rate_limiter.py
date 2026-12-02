"""
Rate Limiter
Polite scraping with per-domain rate limiting
"""

import time
from typing import Dict
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


class RateLimiter:
    """Per-domain rate limiter for polite scraping"""
    
    def __init__(self, requests_per_second: int = 1):
        """
        Initialize rate limiter
        
        Args:
            requests_per_second: Max requests per second per domain
        """
        self. requests_per_second = requests_per_second
        self.min_interval = 1.0 / requests_per_second
        
        # Track last request time per domain
        self.last_request:  Dict[str, float] = defaultdict(float)
    
    def wait(self, domain: str):
        """
        Wait if necessary to respect rate limit
        
        Args: 
            domain: Domain name (e.g., "github.com")
        """
        now = time.time()
        last = self.last_request[domain]
        
        if last > 0:
            elapsed = now - last
            
            if elapsed < self.min_interval:
                wait_time = self.min_interval - elapsed
                logger.debug(f"Rate limiting: waiting {wait_time:.2f}s for {domain}")
                time.sleep(wait_time)
        
        self.last_request[domain] = time.time()