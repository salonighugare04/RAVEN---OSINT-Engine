"""
Enrichment Node - Enhance profiles before critic validation

Sits between web_harvester and critic in the workflow.
"""

import logging
from typing import Dict, Any
from datetime import datetime

from orchestrator.state import AgentState
from orchestrator.config import get_config

logger = logging.getLogger(__name__)


def enrichment_node(state: AgentState) -> Dict[str, Any]:
    """
    Enrichment Node: Cross-reference profiles and mark for validation
    
    This is a simple integration point that:
    1. Checks web harvester results
    2. Logs enrichment status
    3. Prepares profiles for critic validation
    
    Args:
        state: Current agent state
    
    Returns:
        State updates
    """
    logger.info(" Enrichment Node: Validating enriched profiles")
    
    # Get unified profile from state
    unified_profile = state.get("unified_profile")
    
    if not unified_profile or not unified_profile.platforms:
        logger.warning("No profiles to enrich")
        return {
            "enrichment_complete": True,
            "enrichment_warnings": ["No profiles found for enrichment"]
        }
    
    platforms = unified_profile.platforms
    enrichment_warnings = []
    
    logger.info(f"Analyzing {len(platforms)} profiles...")
    
    # 1. Check for enriched profiles (from web_harvester)
    enriched_count = sum(1 for p in platforms if p.get("enriched", False))
    logger.info(f" {enriched_count}/{len(platforms)} profiles were enriched via web scraping")
    
    # 2. Cross-reference check: Username consistency
    usernames = set(p.get("username") for p in platforms if p.get("username"))
    if len(usernames) > 1:
        enrichment_warnings.append(
            f" Multiple usernames detected: {usernames}"
        )
        logger.warning(f"Multiple usernames: {usernames}")
    
    # 3. Check data completeness
    avg_completeness = sum(
        p.get("data_completeness", 0) for p in platforms
    ) / len(platforms) if platforms else 0
    
    logger.info(f" Average data completeness: {avg_completeness:.0%}")
    
    if avg_completeness < 0.2:
        enrichment_warnings.append(
            " Low data completeness - profiles may be incomplete"
        )
    
    # 4. Check if enrichment was insufficient
    if enriched_count == 0 and len(platforms) > 10:
        enrichment_warnings.append(
            "ℹ No web enrichment succeeded - using tool data only"
        )
        logger.info("No web enrichment succeeded - using OSINT tool data as-is")
    
    logger.info(f" Enrichment validation complete")
    logger.info(f" Warnings: {len(enrichment_warnings)}")
    
    return {
        "enrichment_complete": True,
        "enrichment_warnings": enrichment_warnings,
        "enrichment_timestamp": datetime.now().isoformat()
    }