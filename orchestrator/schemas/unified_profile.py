from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime


class ProfileSource(BaseModel):
    """Evidence trail for a profile attribute"""
    tool:  str = Field(..., description="Tool that found this info")
    confidence: float = Field(... , ge=0.0, le=1.0, description="Tool's confidence")
    raw_data: Dict[str, Any] = Field(default_factory=dict, description="Original data")
    timestamp: datetime = Field(default_factory=datetime. now)


class UnifiedProfile(BaseModel):
    """
    Merged entity representing a person across multiple platforms.
    
    Created by Aggregator, validated by Critic.
    """
    
    # Primary identifiers (what we searched for)
    search_username: Optional[str] = None
    search_email: Optional[str] = None
    
    # Discovered platforms
    platforms: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="List of confirmed profiles:  [{platform, url, username, ... }]"
    )
    
    # Aggregated attributes
    real_name: Optional[str] = Field(None, description="Most likely real name")
    location: Optional[str] = Field(None, description="Most likely location")
    bio: Optional[str] = Field(None, description="Aggregated biography")
    profile_photo_urls: List[str] = Field(default_factory=list, description="Profile pictures")
    
    # Email-specific
    email_confirmed: bool = Field(False, description="Email existence confirmed")
    email_registrations: List[str] = Field(default_factory=list, description="Sites where email is registered")
    
    # Google-specific (from GHunt)
    gaia_id: Optional[str] = Field(None, description="Google Gaia ID")
    google_services: List[str] = Field(default_factory=list, description="Google services used")
    #Aggregated identity data 
    verified_identity: Dict[str,Any] = Field(default_factory=dict, description="Verified identity data from various sources")

    social_stats: Dict[str,Any] =Field(default_factory=dict, description="Aggregated social media statistics")

    # Evidence trails (which tool found what)
    sources: Dict[str, List[ProfileSource]] = Field(
        default_factory=dict,
        description="Map of attribute -> sources, e.g., {'real_name': [ProfileSource(... )]}"
    )
    
    # Confidence scoring
    overall_confidence: float = Field(0.0, ge=0.0, le=1.0, description="Aggregated confidence")
    platform_count: int = Field(0, description="Number of confirmed platforms")
    
    # Metadata
    created_at: datetime = Field(default_factory=datetime.now)
    last_updated: datetime = Field(default_factory=datetime.now)
    
    #  Data quality metrics
    profiles_with_bio: int = 0
    profiles_with_location: int = 0
    profiles_with_avatar: int = 0
    profiles_with_stats: int = 0
    average_data_completeness: float = 0.0
    
    def add_platform(self, platform: str, url: str, tool: str, confidence: float, **extra):
        """Add a discovered platform"""
        self.platforms. append({
            "platform": platform,
            "url": url,
            "tool": tool,
            "confidence": confidence,
            "discovered_at": datetime.now().isoformat(),
            **extra
        })

        self.update_platform_count()

    def update_platform_count(self):
        """Update platform count from platforms list"""
        self.platform_count = len(self.platforms)
    
    def add_source(self, attribute: str, tool: str, confidence: float, raw_data: Dict = None):
        """Add evidence for an attribute"""
        if attribute not in self.sources:
            self.sources[attribute] = []
        
        self.sources[attribute].append(ProfileSource(
            tool=tool,
            confidence=confidence,
            raw_data=raw_data or {}
        ))
    
    def get_high_confidence_platforms(self, threshold: float = 0.7) -> List[Dict]: 
        """Get platforms above confidence threshold"""
        return [p for p in self.platforms if p. get("confidence", 0) >= threshold]
    
    def to_summary(self) -> Dict[str, Any]:
        """Generate human-readable summary"""
        return {
            "search_query": {
                "username": self.search_username,
                "email":  self.search_email
            },
            "findings": {
                "platforms_found": self.platform_count,
                "high_confidence_platforms": len(self.get_high_confidence_platforms()),
                "email_confirmed": self.email_confirmed,
                "real_name": self.real_name,
                "location": self. location
            },
            "confidence": {
                "overall": round(self.overall_confidence, 2),
                "rating": self._confidence_rating()
            }
        }
    
    def _confidence_rating(self) -> str:
        """Human-readable confidence rating"""
        if self.overall_confidence >= 0.8:
            return "Very High"
        elif self.overall_confidence >= 0.6:
            return "High"
        elif self.overall_confidence >= 0.4:
            return "Medium"
        elif self.overall_confidence >= 0.2:
            return "Low"
        else:
            return "Very Low"

    def calculate_verified_identity(self) -> Dict[str, Any]:
        """
        Aggregate identity data from all platforms
        Uses consensus and confidence scoring
        """
        identity = {}
        
        # Collect all mentions
        names = []
        locations = []
        bios = []
        emails = []
        
        for platform in self.platforms:
            enriched = platform.get("enriched_data", {})
            
            if enriched.get("full_name"):
                names.append(enriched["full_name"])
            if enriched.get("location"):
                locations.append(enriched["location"])
            if enriched.get("bio"):
                bios.append(enriched["bio"])
            if enriched.get("email"):
                emails.append(enriched["email"])
        
        # Find consensus (most common value)
        if names:
            identity["full_name"] = max(set(names), key=names.count)
            identity["name_confidence"] = names.count(identity["full_name"]) / len(names)
        
        if locations:
            identity["location"] = max(set(locations), key=locations.count)
            identity["location_confidence"] = locations.count(identity["location"]) / len(locations)
        
        if emails:
            identity["email"] = max(set(emails), key=emails.count)
        
        if bios:
            # Use longest bio (usually most complete)
            identity["bio"] = max(bios, key=len)
        
        return identity
    
    def calculate_social_stats(self) -> Dict[str, int]:
        """Aggregate social statistics"""
        stats = {
            "total_followers": 0,
            "total_following": 0,
            "total_repos": 0,
            "total_posts": 0,
            "profiles_with_stats": 0
        }
        
        for platform in self.platforms:
            enriched = platform.get("enriched_data", {})
            
            if enriched.get("followers"):
                stats["total_followers"] += enriched["followers"]
                stats["profiles_with_stats"] += 1
            if enriched.get("following"):
                stats["total_following"] += enriched["following"]
            if enriched.get("public_repos"):
                stats["total_repos"] += enriched["public_repos"]
        
        return stats
    
    def calculate_data_quality_metrics(self):
        """Calculate data quality metrics"""
        if not self.platforms:
            return
        
        self.profiles_with_bio = sum(1 for p in self.platforms if p.get("has_bio"))
        self.profiles_with_location = sum(1 for p in self.platforms if p.get("has_location"))
        self.profiles_with_stats = sum(1 for p in self.platforms if p.get("has_stats"))
        
        completeness_scores = [p.get("data_completeness", 0) for p in self.platforms]
        self.average_data_completeness = sum(completeness_scores) / len(completeness_scores) if completeness_scores else 0.0

