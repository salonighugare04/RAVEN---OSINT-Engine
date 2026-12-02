from typing import List, Dict, Any
from urllib.parse import urlparse
import difflib


def deduplicate_urls(urls: List[str]) -> List[str]:
    """
    Deduplicate URLs by normalizing and comparing.
    
    Args:
        urls: List of URLs
    
    Returns:
        Deduplicated list
    """
    seen = set()
    unique = []
    
    for url in urls:
        # Normalize URL
        normalized = normalize_url(url)
        
        if normalized not in seen:
            seen.add(normalized)
            unique.append(url)  # Keep original format
    
    return unique


def normalize_url(url: str) -> str:
    """Normalize URL for comparison"""
    parsed = urlparse(url. lower())
    
    # Remove trailing slashes, www, and common params
    path = parsed.path.rstrip('/')
    netloc = parsed.netloc.replace('www.', '')
    
    return f"{parsed.scheme}://{netloc}{path}"


def find_duplicates(items: List[Dict[str, Any]], key:  str = 'url', threshold: float = 0.9) -> List[List[int]]:
    """
    Find duplicate items based on fuzzy string matching.
    
    Args:
        items: List of dictionaries
        key: Key to compare
        threshold: Similarity threshold (0-1)
    
    Returns:
        List of duplicate groups (indices)
    """
    duplicates = []
    seen_indices = set()
    
    for i, item1 in enumerate(items):
        if i in seen_indices:
            continue
        
        group = [i]
        value1 = str(item1.get(key, ''))
        
        for j, item2 in enumerate(items[i+1:], start=i+1):
            if j in seen_indices:
                continue
            
            value2 = str(item2.get(key, ''))
            
            # Calculate similarity
            similarity = difflib. SequenceMatcher(None, value1, value2).ratio()
            
            if similarity >= threshold:
                group.append(j)
                seen_indices.add(j)
        
        if len(group) > 1:
            duplicates. append(group)
            seen_indices.update(group)
    
    return duplicates


def merge_platform_data(platforms: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Merge duplicate platform entries.
    
    Takes the highest confidence, most complete data. 
    
    Args:
        platforms: List of platform dictionaries
    
    Returns:
        Merged platform data
    """
    if not platforms:
        return {}
    
    # Sort by confidence (highest first)
    sorted_platforms = sorted(
        platforms,
        key=lambda p: p.get('confidence', 0),
        reverse=True
    )
    
    # Start with highest confidence platform
    merged = sorted_platforms[0]. copy()
    
    # Merge additional data from other platforms
    for platform in sorted_platforms[1:]:
        for key, value in platform.items():
            if key not in merged or not merged[key]: 
                merged[key] = value
            elif key == 'tool':
                # Combine tool names
                if value not in merged['tool']:
                    merged['tool'] = f"{merged['tool']}, {value}"
    
    return merged