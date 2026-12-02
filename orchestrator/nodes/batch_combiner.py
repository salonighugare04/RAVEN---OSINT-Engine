"""
Batch Profile Combiner
Combines outputs from multiple username searches into unified data structure
"""
import logging
from typing import List, Dict, Any
from datetime import datetime
from pathlib import Path
import json

logger = logging.getLogger(__name__)


def batch_combiner_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Combine multiple search results into single batch data
    
    Input: state with batch_searches (list of individual results)
    Output: combined_batch_data (single unified structure)
    
    Example:
    Input: 3 searches (nasa, spacex, github)
    Output: 1 combined file with all profiles + metadata
    """
    
    batch_searches = state.get("batch_searches")
    
    if not batch_searches or len(batch_searches) <= 1:
        logger.warning(" Batch combiner: Not a batch or single search")
        return state
    
    logger.info(f" Batch Combiner: Combining {len(batch_searches)} searches")
    
    # ========================================
    # STEP 1: Validate and extract data
    # ========================================
    
    combined_data = {
        "batch_id": state.get("batch_id", f"batch_{datetime.now().timestamp()}"),
        "batch_info": {
            "total_searches": len(batch_searches),
            "search_usernames": [],
            "created_at": datetime.now().isoformat(),
            "mode": state.get("mode", "balanced"),
            "timeout": state.get("timeout", 120)
        },
        "individual_results": [],
        "unified_profiles": {},
        "statistics": {
            "total_profiles_found": 0,
            "total_unique_entities": 0,
            "average_confidence": 0.0,
            "shared_platforms": {},
            "location_summary": {}
        },
        "cross_references": {
            "shared_platforms": {},
            "shared_entities": {}
        }
    }
    
    # ========================================
    # STEP 2: Extract and normalize each result
    # ========================================
    
    all_profiles = {} # username → profiles
    confidence_sum = 0
    
    for idx, search in enumerate(batch_searches, 1):
        username = search.get("username", f"user_{idx}")
        
        logger.info(f" {idx}. Processing: {username}")
        
        # Extract profile data - use refined_profile not profile
        refined_profile = search.get("refined_profile", {})
        
        if refined_profile is None:
            logger.warning(f"Refined profile is None for {username}, skipping")
            continue
        
        # Get platforms from refined_profile structure
        strong_matches = refined_profile.get("strong_matches", [])
        possible_matches = refined_profile.get("possible_matches", [])
        needs_review = refined_profile.get("needs_review", [])
        
        platforms = strong_matches + possible_matches + needs_review
        
        location = refined_profile.get("location", "Unknown")
        confidence = refined_profile.get("adjusted_confidence", 0) or 0
        
        # Store in combined data
        combined_data["batch_info"]["search_usernames"].append(username)
        
        individual_result = {
            "search_username": username,
            "platforms_count": len(platforms),
            "confidence": confidence,
            "location": location,
            "email_confirmed": refined_profile.get("email_confirmed", False),
            "platforms": platforms,
            "real_name": refined_profile.get("demographics", {}).get("name"),
            "bio": refined_profile.get("demographics", {}).get("bio"),
            "validation_status": search.get("status", "unknown"),
            "execution_time": search.get("execution_time", 0)
        }
        
        combined_data["individual_results"].append(individual_result)
        all_profiles[username] = platforms
        
        combined_data["statistics"]["total_profiles_found"] += len(platforms)
        confidence_sum += confidence
        
        # Track locations
        if location != "Unknown":
            combined_data["statistics"]["location_summary"][location] = \
                combined_data["statistics"]["location_summary"].get(location, 0) + 1
        
        logger.info(f" {len(platforms)} profiles, {confidence:.0%} confidence, Location: {location}")
    
    # Calculate average confidence
    if batch_searches:
        combined_data["statistics"]["average_confidence"] = confidence_sum / len(batch_searches)
    
    # ========================================
    # STEP 3: Find shared platforms across users
    # ========================================
    
    logger.info(" Finding shared platforms across users...")
    
    shared_platforms = find_shared_platforms(all_profiles)
    combined_data["cross_references"]["shared_platforms"] = shared_platforms
    combined_data["statistics"]["shared_platforms"] = {
        platform: data["users"] for platform, data in shared_platforms.items()
    }
    
    logger.info(f" Found {len(shared_platforms)} shared platforms")
    
    # ========================================
    # STEP 4: Merge profiles by similarity
    # ========================================
    
    logger.info(" Merging duplicate profiles within searches...")
    
    for username, profiles in all_profiles.items():
        logger.info(f" Merging {username}: {len(profiles)} profiles")
        
        # Group similar profiles
        merged = merge_similar_profiles(profiles)
        
        combined_data["unified_profiles"][username] = {
            "original_count": len(profiles),
            "merged_count": len(merged),
            "profiles": merged,
            "duplicates_removed": len(profiles) - len(merged)
        }
        
        combined_data["statistics"]["total_unique_entities"] += len(merged)
        
        logger.info(f" Merged to {len(merged)} unique profiles")
    
    # ========================================
    # STEP 5: Identify potentially shared entities
    # ========================================
    
    logger.info(" Identifying shared entities (same person across usernames)...")
    
    shared_entities = find_shared_entities(combined_data["unified_profiles"])
    combined_data["cross_references"]["shared_entities"] = shared_entities
    
    logger.info(f" Found {len(shared_entities)} potential shared entities")
    
    # ========================================
    # STEP 6: Save combined batch file
    # ========================================
    
    output_dir = Path("data/outputs/batches")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    batch_id = combined_data["batch_id"]
    batch_file = output_dir / f"{batch_id}_combined.json"
    
    with open(batch_file, 'w', encoding='utf-8') as f:
        json.dump(combined_data, f, indent=2, default=str)
    
    logger.info(f" Combined batch saved: {batch_file}")
    
    # ========================================
    # STEP 7: Generate batch summary
    # ========================================
    
    summary = generate_batch_summary(combined_data)
    summary_file = output_dir / f"{batch_id}_summary.txt"
    
    with open(summary_file, 'w', encoding='utf-8') as f:
        f.write(summary)
    
    logger.info(f" Batch summary saved: {summary_file}")
    
    return {
        **state,
        "combined_batch_data": combined_data,
        "batch_files": {
            "combined_json": str(batch_file),
            "summary_txt": str(summary_file)
        }
    }


def find_shared_platforms(all_profiles: Dict[str, List]) -> Dict[str, Dict]:
    """
    Find platforms that appear in multiple username searches
    
    Example:
    nasa: [GitHub, Twitter, LinkedIn]
    spacex: [GitHub, Twitter, Facebook]
    github: [GitHub, GitLab]
    
    Output:
    {
        "github": {"count": 3, "users": ["nasa", "spacex", "github"], "confidence": [1.0, 1.0, 1.0]},
        "twitter": {"count": 2, "users": ["nasa", "spacex"], "confidence": [1.0, 1.0]},
        ...
    }
    """
    
    shared = {}
    
    for username, profiles in all_profiles.items():
        for profile in profiles:
            platform = profile.get("platform", "").lower()
            
            if not platform:
                continue
            
            if platform not in shared:
                shared[platform] = {
                    "count": 0,
                    "users": [],
                    "confidence_scores": [],
                    "urls": []
                }
            
            shared[platform]["count"] += 1
            shared[platform]["users"].append(username)
            shared[platform]["confidence_scores"].append(profile.get("confidence", 0))
            shared[platform]["urls"].append(profile.get("url", ""))
    
    # Filter: only platforms found in multiple searches
    return {
        platform: data 
        for platform, data in shared.items() 
        if len(set(data["users"])) > 1 # Found in multiple different users
    }


def merge_similar_profiles(profiles: List[Dict]) -> List[Dict]:
    """
    Merge duplicate profiles within a single search
    
    Example:
    Input: [GitHub (via Sherlock), GitHub (via Maigret), GitHub (gist), Kaggle]
    Output: [GitHub (merged), Kaggle]
    """
    
    merged = []
    processed = set()
    
    for i, profile1 in enumerate(profiles):
        if i in processed:
            continue
        
        duplicates = [profile1]
        
        # Find matching profiles
        for j, profile2 in enumerate(profiles[i+1:], start=i+1):
            if j in processed:
                continue
            
            if is_duplicate_heuristic(profile1, profile2):
                duplicates.append(profile2)
                processed.add(j)
        
        # Merge all duplicates
        if len(duplicates) > 1:
            merged_profile = combine_profiles(duplicates)
            merged.append(merged_profile)
        else:
            merged.append(profile1)
        
        processed.add(i)
    
    return merged


def is_duplicate_heuristic(p1: Dict, p2: Dict) -> bool:
    """
    Quick heuristic check: are these the same profile?
    """
    
    # Rule 1: Exact URL match
    if p1.get("url") == p2.get("url"):
        return True
    
    # Rule 2: Same platform + same username
    if (p1.get("platform") == p2.get("platform") and 
        p1.get("username") == p2.get("username")):
        return True
    
    # Rule 3: GitHub variants
    if ("github" in p1.get("platform", "").lower() and 
        "github" in p2.get("platform", "").lower() and
        p1.get("username") == p2.get("username")):
        return True
    
    return False


def combine_profiles(duplicates: List[Dict]) -> Dict:
    """
    Combine duplicate profiles into one, taking best data from each
    
    Priority: Highest confidence first
    """
    
    # Sort by confidence (highest first)
    sorted_dupes = sorted(duplicates, key=lambda x: x.get("confidence", 0), reverse=True)
    
    combined = {
        "platform": sorted_dupes[0].get("platform"),
        "url": sorted_dupes[0].get("url"),
        "username": sorted_dupes[0].get("username"),
        "confidence": max(d.get("confidence", 0) for d in duplicates), # Max confidence
        "full_name": next((d.get("full_name") for d in sorted_dupes if d.get("full_name")), None),
        "bio": next((d.get("bio") for d in sorted_dupes if d.get("bio")), None),
        "location": next((d.get("location") for d in sorted_dupes if d.get("location")), None),
        "avatar_url": next((d.get("avatar_url") for d in sorted_dupes if d.get("avatar_url")), None),
        "tools_found_by": ", ".join(set(d.get("tool", "") for d in duplicates if d.get("tool"))),
        "found_count": len(duplicates), # How many sources found this
        "enriched": any(d.get("enriched", False) for d in duplicates),
        "enrichment_method": next((d.get("enrichment_method") for d in sorted_dupes if d.get("enrichment_method")), "none"),
        "source_profiles": [
            {
                "platform": d.get("platform"),
                "tool": d.get("tool"),
                "confidence": d.get("confidence")
            }
            for d in duplicates
        ]
    }
    
    return combined


def find_shared_entities(unified_profiles: Dict[str, Dict]) -> List[Dict]:
    """
    Find if same entity (person) appears in multiple username searches
    
    Example:
    - Search "nasa" finds: GitHub, Twitter, LinkedIn
    - Search "spacex" finds: GitHub, Twitter
    - Search "github" finds: GitHub
    
    Potential shared entity: Same GitHub account used by multiple searches
    
    Returns:
    [
        {
            "entity_type": "github_account",
            "username": "nasa_github",
            "found_in_searches": ["nasa", "spacex"],
            "confidence": 0.95
        }
    ]
    """
    
    shared_entities = []
    
    # Get all profiles grouped by platform
    platform_profiles = {}
    
    for search_username, data in unified_profiles.items():
        for profile in data.get("profiles", []):
            platform = profile.get("platform", "").lower()
            
            if platform not in platform_profiles:
                platform_profiles[platform] = []
            
            platform_profiles[platform].append({
                "search_username": search_username,
                "profile": profile,
                "confidence": profile.get("confidence", 0)
            })
    
    # Check for profiles that appear in multiple searches on same platform
    for platform, entries in platform_profiles.items():
        if len(entries) > 1:
            # Multiple entries for same platform = potential shared entity
            
            # Check if URLs match (exact same profile)
            urls = [e["profile"].get("url") for e in entries]
            usernames = [e["profile"].get("username") for e in entries]
            
            if len(set(urls)) == 1: # All same URL
                shared_entities.append({
                    "entity_type": "shared_profile",
                    "platform": platform,
                    "url": urls[0],
                    "username": usernames[0],
                    "found_in_searches": [e["search_username"] for e in entries],
                    "confidence": sum(e["confidence"] for e in entries) / len(entries),
                    "count": len(entries)
                })
    
    return shared_entities


def generate_batch_summary(combined_data: Dict) -> str:
    """
    Generate human-readable batch summary
    """
    
    summary = f"""
{'='*80}
BATCH OSINT REPORT - SUMMARY
{'='*80}

Batch ID: {combined_data['batch_id']}
Generated: {combined_data['batch_info']['created_at']}
Mode: {combined_data['batch_info']['mode']}
Timeout: {combined_data['batch_info']['timeout']}s

{'='*80}
SEARCHES INCLUDED
{'='*80}

Total Searches: {combined_data['batch_info']['total_searches']}

"""
    
    # Individual results
    for idx, result in enumerate(combined_data['individual_results'], 1):
        summary += f"""
{idx}. {result['search_username'].upper()}
   Platforms Found: {result['platforms_count']}
   Confidence: {result['confidence']:.0%}
   Location: {result['location']}
   Email Confirmed: {result['email_confirmed']}
   Status: {result['validation_status']}
   Execution Time: {result['execution_time']:.1f}s
"""
    
    # Statistics
    summary += f"""

{'='*80}
BATCH STATISTICS
{'='*80}

Total Profiles Found: {combined_data['statistics']['total_profiles_found']}
Unique Entities: {combined_data['statistics']['total_unique_entities']}
Average Confidence: {combined_data['statistics']['average_confidence']:.0%}
Shared Platforms: {len(combined_data['statistics']['shared_platforms'])}

Locations Found:
"""
    
    for location, count in combined_data['statistics']['location_summary'].items():
        summary += f" - {location}: {count}\n"
    
    # Shared platforms
    summary += f"""

{'='*80}
SHARED PLATFORMS (Found in multiple searches)
{'='*80}

"""
    
    if combined_data['cross_references']['shared_platforms']:
        for platform, data in combined_data['cross_references']['shared_platforms'].items():
            summary += f"\n{platform.upper()}:\n"
            summary += f" Found in: {', '.join(data['users'])}\n"
            summary += f" URLs: {len(set(data['urls']))} unique\n"
    else:
        summary += "None\n"
    
    # Shared entities
    summary += f"""

{'='*80}
SHARED ENTITIES (Same profile across searches)
{'='*80}

"""
    
    if combined_data['cross_references']['shared_entities']:
        for entity in combined_data['cross_references']['shared_entities']:
            summary += f"\n{entity['platform'].upper()} - {entity['username']}:\n"
            summary += f" Found in searches: {', '.join(entity['found_in_searches'])}\n"
            summary += f" Confidence: {entity['confidence']:.0%}\n"
    else:
        summary += "None\n"
    
    summary += f"""

{'='*80}
UNIFIED PROFILES (Per search username)
{'='*80}

"""
    
    for username, data in combined_data['unified_profiles'].items():
        summary += f"\n{username.upper()}:\n"
        summary += f" Original Profiles: {data['original_count']}\n"
        summary += f" After Merge: {data['merged_count']}\n"
        summary += f" Duplicates Removed: {data['duplicates_removed']}\n"
    
    summary += f"\n{'='*80}\nEnd of Batch Summary\n{'='*80}\n"
    
    return summary