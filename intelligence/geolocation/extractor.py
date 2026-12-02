"""
Geolocation Extractor
Extract, aggregate, and geocode location data from profiles
"""

from typing import Dict, List, Optional, Tuple , Any
import logging
from collections import Counter
import re
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderServiceError

logger = logging.getLogger(__name__)


class GeolocationExtractor:
    """Extract and analyze location data from profiles"""
    
    def __init__(self):
        self.location_cache = {}
        self.country_variations = self._load_country_variations()
     
    def extract_locations(self, platforms: List[Dict]) -> Dict[str, Any]:
        """
        Extract location data from all platforms
        
        Sources:
        1. Explicit 'location' field from profiles
        2. 'state' + 'country' fields
        3. Bio text analysis
        4. Company mentions
        """
        location_mentions = []
        
        for platform in platforms:
            # SOURCE 1: Explicit location field
            if platform.get("location"):
                location_mentions.append({
                    "location": platform["location"],
                    "platform": platform. get("platform"),
                    "confidence": platform. get("confidence", 0.7),
                    "source": "profile_field",
                    "tool": platform.get("tool")
                })
            
            # SOURCE 2: State + Country fields
            if platform.get("state") and platform.get("country"):
                location_str = f"{platform['state']}, {platform['country']}"
                location_mentions.append({
                    "location": location_str,
                    "state": platform["state"],
                    "country": platform["country"],
                    "platform": platform.get("platform"),
                    "confidence": platform.get("confidence", 0.8),
                    "source": "state_country_fields",
                    "tool": platform.get("tool")
                })
            
            # SOURCE 3: Bio text
            bio = platform.get("bio")
            if bio:
                bio_location = self._extract_from_bio(bio)
                if bio_location:
                    bio_location["platform"] = platform. get("platform")
                    bio_location["tool"] = platform.get("tool")
                    location_mentions.append(bio_location)
            
            # SOURCE 4: Company field
            company = platform.get("company") or platform.get("platform_data", {}).get("company")
            if company:
                company_location = self._extract_from_bio(company)
                if company_location:
                    company_location["platform"] = platform.get("platform")
                    company_location["source"] = "company_field"
                    location_mentions.append(company_location)
        
        if not location_mentions:
            return self._empty_geolocation()
        
        logger.info(f"Found {len(location_mentions)} location mentions from {len(platforms)} platforms")
        return self._aggregate_locations(location_mentions)
    
    def _extract_from_bio(self, text: str) -> Optional[Dict]:
        """Extract location from bio text"""
        if not text or len(text) < 10:
            return None
        
        # Pattern: "City, Country" or "State, Country"
        patterns = [
            r'([A-Z][a-z]+(? :\s+[A-Z][a-z]+)?)\s*,\s*(India|USA|UK|Canada)',
            r'📍\s*([^,\n]+(?:,\s*[^,\n]+)?)',
            r'Location:\s*([^,\n]+(?:,\s*[^,\n]+)?)',
        ]
        
        for pattern in patterns:
            try:
                match = re.search(pattern, text)
                if match:
                    if len(match.groups()) == 2:
                        state, country = match.groups()
                        return {
                            "location": f"{state}, {country}",
                            "state": state. strip(),
                            "country": country.strip(),
                            "confidence": 0.6,
                            "source": "bio_text"
                        }
                    else:
                        return {
                            "location": match. group(1).strip(),
                            "confidence": 0.5,
                            "source": "bio_text"
                        }
            except: 
                continue
        
        return None
    
    def _aggregate_locations(self, mentions: List[Dict]) -> Dict[str,Any]:
        """Aggregate location mentions and find consensus"""
        
        # Extract all location strings
        locations = []
        countries = set()
        states = set()
        
        for mention in mentions:
            loc_str = mention.get("location")
            if loc_str: 
                locations.append(loc_str)
            
            if mention.get("country"):
                countries.add(mention["country"])
            
            if mention.get("state"):
                states.add(mention["state"])
        
        if not locations:
            return self._empty_geolocation()
        
        # Find most common location
        location_counts = Counter(locations)
        primary_location, mention_count = location_counts.most_common(1)[0]
        
        # Calculate confidence
        confidence = min(mention_count / len(mentions), 1.0)
        
        # Boost confidence if multiple tools agree
        tools = set(m.get("tool", "").split(", ")[0] for m in mentions if m.get("tool"))
        if len(tools) > 1:
            confidence = min(confidence + 0.1, 1.0)
        
        logger.info(f"Primary location: {primary_location} (confidence: {confidence:.2f}, {mention_count}/{len(mentions)} mentions)")
        
        return {
            "primary_location": primary_location,
            "coordinates": None, # TODO: Geocode
            "confidence": round(confidence, 2),
            "mentions": mentions,
            "total_mentions": len(mentions),
            "unique_locations": len(set(locations)),
            "countries": list(countries),
            "cities": [], # TODO: Extract cities
            "states": list(states),
            "map_url": self._generate_map_url(primary_location) if primary_location else None
        }
    
    def _generate_map_url(self, location: str) -> str:
        """Generate Google Maps search URL"""
        import urllib.parse
        query = urllib.parse.quote(location)
        return f"https://www.google.com/maps/search/{query}"
    
    def _empty_geolocation(self) -> Dict[str, Any]:
        """Return empty geolocation structure"""
        return {
            "primary_location": None,
            "coordinates": None,
            "confidence": 0.0,
            "mentions": [],
            "total_mentions": 0,
            "unique_locations": 0,
            "countries": [],
            "cities": [],
            "states": [],
            "map_url": None
        }
    
    def _normalize_location(self, location: str) -> str:
        """Normalize location string"""
        # Remove extra whitespace
        normalized = " ".join(location.split())
        
        # Common replacements
        replacements = {
            "USA": "United States",
            "US": "United States",
            "UK": "United Kingdom",
            "UAE": "United Arab Emirates"
        }
        
        for abbr, full in replacements.items():
            if abbr == normalized:
                return full
        
        return normalized
    
    
    def _determine_primary(self, aggregated: List[Dict]) -> Optional[str]:
        """Determine the most likely primary location"""
        if not aggregated:
            return None
        
        # Sort by count and confidence
        sorted_locs = sorted(
            aggregated,
            key=lambda x: (x["count"], x["avg_confidence"]),
            reverse=True
        )
        
        return sorted_locs[0]["location"]
    
    def _extract_countries(self, aggregated: List[Dict]) -> List[str]:
        """Extract country names from locations"""
        countries = []
        
        # Common country patterns (last word or after comma)
        for item in aggregated:
            loc = item["location"]
            
            # Try splitting by comma
            parts = [p.strip() for p in loc.split(",")]
            
            # Last part is often country
            if len(parts) > 1:
                potential_country = parts[-1]
                if len(potential_country) > 2:
                    countries.append(potential_country)
            elif len(parts) == 1 and len(parts[0]) > 2:
                countries.append(parts[0])
        
        # Count and return unique
        country_counter = Counter(countries)
        return [c for c, count in country_counter.most_common(5)]
    
    def _extract_cities(self, aggregated: List[Dict]) -> List[str]:
        """Extract city names from locations"""
        cities = []
        
        for item in aggregated:
            loc = item["location"]
            
            # Try splitting by comma
            parts = [p.strip() for p in loc.split(",")]
            
            # First part is often city
            if len(parts) > 0 and len(parts[0]) > 2:
                cities.append(parts[0])
        
        # Count and return unique
        city_counter = Counter(cities)
        return [c for c, count in city_counter.most_common(5)]
    
    def _geocode_location(self, location: str) -> Optional[Dict]:
        """
        Geocode location to lat/lon
        
        Note: Using a simple approach here. For production, use: 
        - geopy with Nominatim
        - Google Maps Geocoding API
        - MapBox Geocoding API
        """
        # Check cache
        if location in self.location_cache:
            return self.location_cache[location]
        
        # Try importing geopy
        try:
            from geopy.geocoders import Nominatim
            from geopy.exc import GeocoderTimedOut, GeocoderServiceError
            
            geolocator = Nominatim(user_agent="raven_osint")
            
            try: 
                result = geolocator.geocode(location, timeout=5)
                if result:
                    coords = {
                        "lat": result. latitude,
                        "lon": result.longitude,
                        "address": result.address
                    }
                    self. location_cache[location] = coords
                    logger.info(f" Geocoded: {location} → {coords['lat']}, {coords['lon']}")
                    return coords
            except (GeocoderTimedOut, GeocoderServiceError) as e:
                logger. warning(f"Geocoding failed: {e}")
        
        except ImportError:
            logger.warning("geopy not installed - skipping geocoding")
        
        return None
    
    def _calculate_confidence(self, aggregated: List[Dict], primary: str, total_profiles: int) -> float:
        """Calculate confidence in primary location"""
        if not primary or not aggregated:
            return 0.0
        
        # Find primary in aggregated
        primary_data = next((item for item in aggregated if item["location"] == primary), None)
        
        if not primary_data:
            return 0.0
        
        # Factors: 
        # 1. How many profiles mention it
        mention_ratio = primary_data["count"] / total_profiles
        
        # 2. Average confidence of those mentions
        avg_conf = primary_data["avg_confidence"]
        
        # 3. How dominant it is compared to others
        if len(aggregated) > 1:
            second_count = aggregated[1]["count"]
            dominance = primary_data["count"] / (primary_data["count"] + second_count)
        else:
            dominance = 1.0
        
        # Weighted combination
        confidence = (mention_ratio * 0.4) + (avg_conf * 0.3) + (dominance * 0.3)
        
        return round(min(confidence, 1.0), 2)
    

    
    def _load_country_variations(self) -> Dict[str, str]:
        """Load common country name variations"""
        return {
            "USA": "United States",
            "US": "United States",
            "U.S.": "United States",
            "U.S.A.": "United States",
            "UK": "United Kingdom",
            "U.K.": "United Kingdom",
            "UAE": "United Arab Emirates",
            "U.A.E.": "United Arab Emirates"
        }