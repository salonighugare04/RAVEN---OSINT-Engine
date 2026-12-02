"""
Entity Resolution Node - Heuristic → Fuzzy → LLM Pipeline
"""
import logging
from typing import Dict, Any, List

from ..state import AgentState

from ..entity_resolution.heuristic_matcher import apply_heuristic_matching
from ..entity_resolution.fuzzy_matcher import apply_fuzzy_matching
from ..entity_resolution.llm_matcher import apply_llm_matching

logger = logging.getLogger(__name__)


def entity_resolution_node(state: AgentState) -> Dict[str, Any]:
    """
    Entity Resolution: Deduplicate profiles using 3-phase pipeline
    """
    
    logger.info(" Entity Resolution: Starting deduplication pipeline")
    
    unified_profile = state.get("unified_profile")
    user_input = state.get("user_input")
    
    if not unified_profile:
        logger.warning(" No unified profile to resolve")
        return {
            "entity_resolution_summary": "No profile data",
            "profile_clusters": [],
            "entity_recomendations": []
        }
    
    # FIX: Use attribute access, not .get()
    platforms = unified_profile.platforms if hasattr(unified_profile, 'platforms') else []
    
    username = user_input.username if user_input else "unknown"
    
    logger.info(f" Resolving {len(platforms)} platform profiles")
    
    # ========================================
    # PHASE 1: HEURISTIC MATCHING (Fast)
    # ========================================
    logger.info(" Phase 1: Heuristic matching...")
    
    heuristic_groups = apply_heuristic_matching(platforms)
    heuristic_count = len([g for g in heuristic_groups if len(g) > 1])
    
    logger.info(f" Found {heuristic_count} duplicate groups via heuristics")
    
    # ========================================
    # PHASE 2: FUZZY MATCHING (Intermediate)
    # ========================================
    logger.info(" Phase 2: Fuzzy matching...")
    
    fuzzy_matches = apply_fuzzy_matching(platforms, threshold=0.75)
    
    logger.info(f" Found {len(fuzzy_matches)} potential fuzzy matches")
    
    # ========================================
    # PHASE 3: LLM MATCHING (Intelligent)
    # ========================================
    logger.info(" Phase 3: LLM deduplication...")
    
    llm_results = apply_llm_matching(platforms, username)
    
    logger.info(f" LLM assessment: {llm_results.get('overall_assessment', 'Complete')}")
    
    # ========================================
    # CONSOLIDATE RESULTS
    # ========================================
    
    profile_clusters = _consolidate_results(
        platforms,
        heuristic_groups,
        fuzzy_matches,
        llm_results
    )
    
    summary = _generate_summary(profile_clusters, llm_results)
    
    logger.info(f" Entity Resolution Complete:")
    logger.info(f" Clusters: {len(profile_clusters)}")
    logger.info(f" Unique entities: {sum(len(c['profiles']) for c in profile_clusters)}")
    logger.info(f" Duplicates removed: {len(platforms) - sum(len(c['profiles']) for c in profile_clusters)}")
    
    return {
        "entity_resolution_summary": summary,
        "profile_clusters": profile_clusters,
        "entity_recomendations": [llm_results.get("overall_assessment", "")] 
    }


def _consolidate_results(
    platforms: List[Dict],
    heuristic_groups: List,
    fuzzy_matches: List[Dict],
    llm_results: Dict
) -> List[Dict]:
    """Merge results from all 3 phases into final clusters"""
    
    clusters = []
    processed = set()
    max_index = len(platforms) - 1
    
    logger.info(f" Consolidating: {len(platforms)} platforms")
    
    # First: Use definite heuristic matches
    for group in heuristic_groups:
        if len(group) > 1:
            # Validate indices
            if any(i > max_index for i in group):
                logger.warning(f" Heuristic group has invalid indices: {group}")
                continue
            
            cluster_profiles = []
            for i in group:
                p = platforms[i]
                if hasattr(p, 'model_dump'):
                    cluster_profiles.append(p.model_dump())
                else:
                    cluster_profiles.append(p)
            
            cluster = {
                "profiles": cluster_profiles,
                "confidence": 1.0,
                "method": "heuristic",
                "reason": "Exact URL or platform+username match"
            }
            clusters.append(cluster)
            processed.update(group)
            logger.debug(f" Heuristic group: {len(group)} profiles")
    
    # Then: Use definite LLM matches
    for match in llm_results.get("definite_matches", []):
        indices = match.get("group", [])
        
        # Validate indices
        if not indices or any(i > max_index or i < 0 for i in indices):
            logger.warning(f" LLM definite match has invalid indices: {indices} (max: {max_index})")
            continue
        
        if any(i in processed for i in indices):
            logger.debug(f" LLM definite match already processed: {indices}")
            continue
        
        cluster_profiles = []
        for i in indices:
            try:
                p = platforms[i]
                if hasattr(p, 'model_dump'):
                    cluster_profiles.append(p.model_dump())
                else:
                    cluster_profiles.append(p)
            except IndexError:
                logger.warning(f" Index {i} out of range")
                continue
        
        if cluster_profiles:
            cluster = {
                "profiles": cluster_profiles,
                "confidence": match.get("confidence", 0.9),
                "method": "llm_definite",
                "reason": match.get("reasoning", "LLM assessment")
            }
            clusters.append(cluster)
            processed.update(indices)
            logger.debug(f" LLM definite group: {len(indices)} profiles")
    
    # Then: Use possible LLM matches
    for match in llm_results.get("possible_matches", []):
        indices = match.get("group", [])
        
        # Validate indices
        if not indices or any(i > max_index or i < 0 for i in indices):
            logger.warning(f" LLM possible match has invalid indices: {indices}")
            continue
        
        if any(i in processed for i in indices):
            continue
        
        cluster_profiles = []
        for i in indices:
            try:
                p = platforms[i]
                if hasattr(p, 'model_dump'):
                    cluster_profiles.append(p.model_dump())
                else:
                    cluster_profiles.append(p)
            except IndexError:
                logger.warning(f" Index {i} out of range")
                continue
        
        if cluster_profiles:
            cluster = {
                "profiles": cluster_profiles,
                "confidence": match.get("confidence", 0.65),
                "method": "llm_possible",
                "reason": match.get("reasoning", "LLM assessment")
            }
            clusters.append(cluster)
            processed.update(indices)
            logger.debug(f" LLM possible group: {len(indices)} profiles")
    
    # Finally: Single profiles (no matches)
    for i, platform in enumerate(platforms):
        if i not in processed:
            p = platform
            if hasattr(p, 'model_dump'):
                p = p.model_dump()
            
            cluster = {
                "profiles": [p],
                "confidence": 1.0,
                "method": "unique",
                "reason": "Unique profile"
            }
            clusters.append(cluster)
    
    logger.info(f" Consolidated: {len(clusters)} final clusters")
    return clusters


def _generate_summary(clusters: List[Dict], llm_results: Dict) -> str:
    """Generate human-readable summary"""
    
    total_profiles = sum(len(c["profiles"]) for c in clusters)
    duplicate_count = sum(len(c["profiles"]) - 1 for c in clusters if len(c["profiles"]) > 1)
    
    summary = f"""
Entity Resolution Summary:
- Total profiles analyzed: {total_profiles}
- Unique entities found: {len(clusters)}
- Duplicates removed: {duplicate_count}

Assessment: {llm_results.get('overall_assessment', 'Analysis complete')}
    """.strip()
    
    return summary