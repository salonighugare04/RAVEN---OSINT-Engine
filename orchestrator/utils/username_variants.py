from typing import List
import re


def generate_username_variants(username: str) -> List[str]:
    """
    Generate username variations for expanded search.
    
    Examples:
        "john_doe" -> ["john_doe", "johndoe", "john-doe", "john.doe"]
        "nasa" -> ["nasa", "nasa_official", "nasaofficial"]
    
    Args:
        username:  Base username
    
    Returns: 
        List of variants (includes original)
    """
    variants = [username]  # Always include original
    
    # Remove leading @ if present
    clean = username.lstrip("@")
    if clean != username:
        variants.append(clean)
    
    # Common separators
    if "_" in clean:
        # Remove underscores
        variants.append(clean.replace("_", ""))
        # Replace with dash
        variants.append(clean. replace("_", "-"))
        # Replace with dot
        variants. append(clean.replace("_", "."))
    
    if "-" in clean:
        # Remove dashes
        variants.append(clean.replace("-", ""))
        # Replace with underscore
        variants.append(clean.replace("-", "_"))
        # Replace with dot
        variants. append(clean.replace("-", ". "))
    
    if "." in clean and "@" not in clean:  # Avoid email addresses
        # Remove dots
        variants.append(clean.replace(".", ""))
        # Replace with underscore
        variants.append(clean.replace(".", "_"))
        # Replace with dash
        variants.append(clean.replace(".", "-"))
    
    # Add common suffixes for popular accounts
    common_suffixes = ["official", "real", "hq"]
    for suffix in common_suffixes:
        variants.append(f"{clean}_{suffix}")
        variants.append(f"{clean}{suffix}")
    
    # Numbers (common patterns)
    if not any(char.isdigit() for char in clean):  # Only if no numbers yet
        for num in ["1", "2", "123"]:
            variants.append(f"{clean}{num}")
    
    # Deduplicate while preserving order
    seen = set()
    unique_variants = []
    for variant in variants: 
        variant_lower = variant.lower()
        if variant_lower not in seen:
            seen.add(variant_lower)
            unique_variants.append(variant)
    
    return unique_variants[: 10]  # Limit to 10 variants to avoid explosion