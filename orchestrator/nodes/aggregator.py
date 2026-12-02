from typing import Dict, Any, List
import logging
from collections import defaultdict
from datetime import datetime

from .. state import AgentState
from ..schemas.unified_profile import UnifiedProfile, ProfileSource
from tools.tool_result import ToolResult
from orchestrator.parsers.profile_enrichment import ProfileEnricher
from intelligence.geolocation import GeolocationExtractor


logger = logging.getLogger(__name__)


def aggregator_node(state: AgentState) -> Dict[str, Any]:
    """
    Aggregator: Merge tool results into a unified profile. 
    
    Responsibilities: 
    1. Deduplicate findings across tools
    2. Merge consistent data (names, locations, etc.)
    3. Build evidence trails
    4. Calculate overall confidence
    
    Args:
        state: Current agent state
    
    Returns: 
        State updates with unified_profile
    """
    logger.info(" Aggregator: Merging tool results")
    
    tool_results = state.get("tool_results", [])
    user_input = state["user_input"]
    
    if not tool_results:
        logger.warning("No tool results to aggregate")
        return {
            "unified_profile": None,
            "warnings": ["No results to aggregate"]
        }
    
    # Initialize unified profile
    profile = UnifiedProfile(
        search_username=user_input.username,
        search_email=user_input.email,
        search_phone=user_input.phone
    )
    
    # Track platforms by URL to deduplicate
    platform_map = {} # url -> platform data
    
    # Initialize metadata
    metadata = {
        "tools_processed": [],
        "total_raw_results": 0,
        "deduplication_stats": {}
    }
    
    # Aggregate results from each tool
    for result in tool_results: 
        if not result.results:
            continue
        
        tool_name = result.tool_name
        tool_confidence = result.confidence_score
        
        metadata["tools_processed"].append(tool_name)
        metadata["total_raw_results"] += len(result.results)
        
        logger.debug(f"Processing {len(result.results)} results from {tool_name}")
        
        for item in result.results:
            # Handle different result formats
            
            # Username search results (Sherlock, Maigret, Social Analyzer)
            if 'url' in item: 
                url = item['url']
                platform = item.get('platform', item.get('site_name', 'Unknown'))
                
                # Deduplicate by URL
                if url not in platform_map:
                    platform_map[url] = {
                        'platform': platform,
                        'url': url,
                        'username': item.get('username', user_input.username),
                        'tool': tool_name,
                        'confidence': tool_confidence,
                        'metadata': {
                            k: v for k, v in item.items()
                            if k not in ['url', 'platform', 'username']
                        }
                    }
                else:
                    # URL already seen - mark as cross-validated
                    existing_tool = platform_map[url]['tool']
                    if tool_name not in existing_tool:
                        platform_map[url]['tool'] = f"{existing_tool}, {tool_name}"
                    
                    # Update confidence (take max)
                    if tool_confidence > platform_map[url]['confidence']: 
                        platform_map[url]['confidence'] = tool_confidence
            
            # Email search results (Holehe)
            elif 'site' in item or 'email' in item: 
                site = item.get('site', 'Unknown')
                if item.get('exists', False):
                    profile.email_registrations.append(site)
                    profile.email_confirmed = True
            
            # Google/GHunt results
            elif 'gaia_id' in item:
                profile.gaia_id = item['gaia_id']
                if 'services' in item: 
                    profile.google_services. extend(item['services'])
                if 'profile_photo' in item:
                    profile.profile_photo_urls.append(item['profile_photo'])
            
            # Extract common attributes
            if 'name' in item and item['name']:
                if not profile.real_name:
                    profile. real_name = item['name']
                    profile.add_source('real_name', tool_name, tool_confidence, item)
            
            if 'location' in item and item['location']:
                if not profile.location:
                    profile.location = item['location']
                    profile.add_source('location', tool_name, tool_confidence, item)

    # Get merged platforms BEFORE filtering
    merged_platforms = list(platform_map.values())
    
    # Filter false positives FIRST
    merged_platforms = _filter_false_positives(merged_platforms)
    
    # Calculate stats on FILTERED platforms
    stats = _calculate_profile_stats(merged_platforms)
    # 🆕 ENRICH ALL PROFILES
    logger.info(" Enriching profile data...")
    enricher = ProfileEnricher()
    
    enriched_platforms = []
    for platform in merged_platforms:
        tool = platform. get("tool", "unknown")
        enriched = enricher.enrich_profile(platform, tool)
        enriched_platforms. append(enriched)

    stats = _calculate_profile_stats(enriched_platforms)

    # Update Pydantic fields individually (NOT .update()!)
    profile.profiles_with_bio = stats["profiles_with_bio"]
    profile.profiles_with_location = stats["profiles_with_location"]
    profile.profiles_with_avatar = stats["profiles_with_avatar"]
    profile.profiles_with_stats = stats["profiles_with_stats"]
    profile.average_data_completeness = stats["average_data_completeness"]
    
    # Set filtered platforms
    profile.platforms = enriched_platforms
    profile.platform_count = len(enriched_platforms)
    
    # Deduplicate email registrations
    profile.email_registrations = list(set(profile.email_registrations))
    
    # Calculate deduplication stats
    metadata["deduplication_stats"] = {
        "raw_platforms": metadata["total_raw_results"],
        "unique_platforms_before_filter": len(platform_map),
        "unique_platforms_after_filter": len(merged_platforms),
        "false_positives_removed": len(platform_map) - len(merged_platforms)
    }
    
    # Calculate overall confidence
    profile.overall_confidence = _calculate_overall_confidence(
        merged_platforms,
        tool_results
    )
    
    
    # 🆕 EXTRACT GEOLOCATION
    logger.info(" Extracting geolocation data...")
    geo_extractor = GeolocationExtractor()
    geolocation_data = geo_extractor.extract_locations(enriched_platforms)
    
    logger.info(
        f" Aggregation complete: {profile.platform_count} platforms, "
        f"{len(profile.email_registrations)} email registrations, "
        f"{profile.overall_confidence:.0%} confidence"
    )
    
    if geolocation_data. get("primary_location"):
        logger.info(f" Primary location: {geolocation_data['primary_location']}")
    
    # Debug info
    debug_info = {
        "aggregator": {
            "platforms_found": profile.platform_count,
            "email_registrations": len(profile.email_registrations),
            "has_gaia_id": bool(profile.gaia_id),
            "has_real_name": bool(profile.real_name),
            "has_location": bool(profile.location),
            "overall_confidence": profile.overall_confidence,
            "cross_validated_platforms": len([p for p in profile.platforms if ',' in p. get('tool', '')])
        }
    }

    return {
        "unified_profile": profile,
        "debug_info": {**state.get("debug_info", {}), **debug_info},
        "aggregation_metadata": metadata,
        "geolocation_data": geolocation_data
    }


def _calculate_overall_confidence(platforms: List[Dict], tool_results: List) -> float:
    """Calculate overall confidence score"""
    if not platforms:
        return 0.0
    
    # Base confidence on platform count
    platform_count = len(platforms)
    
    if platform_count == 0:
        return 0.0
    elif platform_count == 1:
        base = 0.3
    elif platform_count <= 3:
        base = 0.5
    elif platform_count <= 10:
        base = 0.7
    elif platform_count <= 50:
        base = 0.85
    else:
        base = 0.95
    
    # Boost for cross-validation
    cross_validated = len([p for p in platforms if ',' in p.get('tool', '')])
    if cross_validated > 0:
        boost = min(cross_validated * 0.02, 0.15) # Max +15%
        base = min(base + boost, 1.0)
    
    # Average platform confidences
    platform_confidences = [p.get('confidence', 0.5) for p in platforms]
    avg_confidence = sum(platform_confidences) / len(platform_confidences)
    
    # Weighted combination
    final_confidence = (base * 0.6) + (avg_confidence * 0.4)
    
    return round(final_confidence, 2)


def _calculate_profile_stats(platforms: List[Dict]) -> Dict:
    """Calculate accurate profile statistics"""
    
    profiles_with_bio = len([p for p in platforms if p.get("bio")])
    profiles_with_location = len([p for p in platforms if p.get("location") or p.get("state")])
    profiles_with_avatar = len([p for p in platforms if p.get("avatar_url")])
    profiles_with_stats = len([p for p in platforms if p.get("followers") is not None or p.get("following") is not None])
    
    # Calculate data completeness
    completeness_scores = []
    for p in platforms: 
        score = 0
        total_fields = 10
        
        if p.get("bio"): score += 1
        if p.get("location") or p.get("state"): score += 1
        if p.get("avatar_url"): score += 1
        if p.get("full_name"): score += 1
        if p.get("followers") is not None: score += 1
        if p.get("following") is not None: score += 1
        if p.get("email"): score += 1
        if p.get("website"): score += 1
        if p.get("created_at"): score += 1
        if p.get("platform_data") and len(p["platform_data"]) > 0: score += 1
        
        completeness_scores.append(score / total_fields)
    
    avg_completeness = sum(completeness_scores) / len(completeness_scores) if completeness_scores else 0.0
    
    return {
        "profiles_with_bio": profiles_with_bio,
        "profiles_with_location": profiles_with_location,
        "profiles_with_avatar": profiles_with_avatar,
        "profiles_with_stats": profiles_with_stats,
        "average_data_completeness": round(avg_completeness, 2)
    }


def _filter_false_positives(platforms: List[Dict]) -> List[Dict]:
    """Remove false positive platforms"""
    filtered = []
    removed_count = 0
    
    for platform in platforms:
        url = platform.get("url", "").lower()
        platform_name = platform.get("platform", "").lower()
        confidence = platform.get("confidence", 0)
        
        # Filter 1: OP. GG search results
        if "op.gg/summoners/search" in url:
            logger.debug(f"Filtered OP. GG search: {url}")
            removed_count += 1
            continue
        
        # Filter 2: Fandom user pages with no data
        if "fandom. com" in url and "/wiki/user:" in url. lower():
            if not platform.get("bio") and not platform.get("avatar_url"):
                logger.debug(f"Filtered Fandom reservation: {url}")
                removed_count += 1
                continue
        
        # Filter 3: OpenSea with no data
        if "opensea.io" in url:
            if not platform.get("bio") and not platform.get("avatar_url") and confidence < 0.9:
                logger.debug(f"Filtered OpenSea no-data: {url}")
                removed_count += 1
                continue
        
        # Filter 4: Generic search result URLs
        if any(x in url for x in ["/search? ", "? username=", "?user=", "?q="]):
            if confidence < 0.9 and not platform.get("bio"):
                logger.debug(f"Filtered search URL: {url}")
                removed_count += 1
                continue
        
        # Keep everything else
        filtered.append(platform)
    
    if removed_count > 0:
        logger.info(f" Filtered {removed_count} false positives ({len(filtered)} real profiles remaining)")
    
    return filtered