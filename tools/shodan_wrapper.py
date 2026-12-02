"""
Shodan API wrapper - Optimized for free tier
Uses only host lookups (free) instead of searches (paid)
"""

import logging
import os
from typing import Dict, List, Any, Optional
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

load_dotenv()


class ShodanWrapper:
    """Shodan API wrapper optimized for free tier"""
    
    def __init__(self, api_key: str = None):
        """Initialize Shodan wrapper"""
        self.api_key = api_key or os.getenv("SHODAN_API_KEY")
        
        if not self.api_key:
            logger.warning(" SHODAN_API_KEY not found")
            self.client = None
            return
        
        try:
            import shodan
            self.client = shodan.Shodan(self.api_key)
            logger.info(" Shodan client initialized")
        except ImportError:
            logger.error(" shodan library not installed")
            self.client = None
        except Exception as e:
            logger.error(f" Failed to initialize Shodan: {e}")
            self.client = None
    
    def host(self, ip: str, minify: bool = True) -> Dict[str, Any]:
        """
        Get information about a specific IP address (FREE TIER)
        
        Args:
            ip: IP address to lookup
            minify: Return minimal data to save credits
            
        Returns:
            IP information with ports, services, vulns, etc.
        """
        if not self.client:
            logger.error(" Shodan client not initialized")
            return {"data": {}, "error": "Client not initialized", "success": False}
        
        try:
            logger.info(f" Shodan Host Lookup: {ip}")
            
            # minify=True returns only essential data
            host_data = self.client.host(ip, minify=minify)
            
            logger.info(f" Found data for {ip}")
            
            # Extract key info
            extracted = {
                "ip": ip,
                "organization": host_data.get("org", "N/A"),
                "country": host_data.get("country_name", "N/A"),
                "city": host_data.get("city", "N/A"),
                "latitude": host_data.get("latitude"),
                "longitude": host_data.get("longitude"),
                "open_ports": host_data.get("ports", []),
                "hostnames": host_data.get("hostnames", []),
                "asn": host_data.get("asn", "N/A"),
                "isp": host_data.get("isp", "N/A"),
                "services": []
            }
            
            # Extract services from banners
            banners = host_data.get("data", [])
            for banner in banners[:5]: # Limit to 5
                service = {
                    "port": banner.get("port"),
                    "product": banner.get("product", "Unknown"),
                    "version": banner.get("version"),
                    "cpe": banner.get("cpe"),
                }
                extracted["services"].append(service)
            
            logger.info(f" Open ports: {extracted['open_ports']}")
            logger.info(f" Services: {len(extracted['services'])}")
            
            return {
                "data": extracted,
                "raw": host_data,
                "ip": ip,
                "success": True
            }
        
        except Exception as e:
            logger.error(f" Shodan host lookup failed: {e}")
            return {
                "data": {},
                "ip": ip,
                "error": str(e),
                "success": False
            }
    
    def dns_lookup(self, hostname: str) -> Dict[str, Any]:
        """
        Lookup DNS records for a hostname (FREE TIER)
        
        Args:
            hostname: Domain/hostname to lookup
            
        Returns:
            DNS information and resolved IPs
        """
        if not self.client:
            return {"data": {}, "error": "Client not initialized", "success": False}
        
        try:
            logger.info(f" Shodan DNS Lookup: {hostname}")
            
            # DNS lookup returns all subdomains and IPs
            dns_data = self.client.dns.domain_info(hostname)
            
            logger.info(f" Found DNS data for {hostname}")
            
            return {
                "data": dns_data,
                "hostname": hostname,
                "success": True
            }
        
        except Exception as e:
            logger.error(f" DNS lookup failed: {e}")
            return {
                "data": {},
                "hostname": hostname,
                "error": str(e),
                "success": False
            }
    
    def get_account_info(self) -> Dict[str, Any]:
        """Get account information (FREE)"""
        if not self.client:
            return {"error": "Client not initialized", "success": False}
        
        try:
            logger.info(" Fetching Shodan account info")
            
            info = self.client.info()
            
            logger.info(f" Account info:")
            logger.info(f" Plan: {info.get('plan', 'N/A')}")
            logger.info(f" Credits: {info.get('credits', 0)}")
            
            return {
                "plan": info.get("plan", "free"),
                "credits": info.get("credits", 0),
                "success": True
            }
        
        except Exception as e:
            logger.error(f" Failed to get account info: {e}")
            return {"error": str(e), "success": False}