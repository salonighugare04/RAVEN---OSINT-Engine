"""
Web Harvester Node
Orchestrator integration for profile enrichment
"""

from typing import Dict, Any
import logging

from .. state import AgentState
from intelligence.web_harvester import WebHarvester
from .. config import get_config

logger = logging.getLogger(__name__)


def web_harvester_node(state: AgentState) -> Dict[str, Any]:
    """
    Web Harvester: Enrich profiles via web scraping
    """
    logger.info(" Web Harvester: Enriching profiles")
    
    config = get_config()
    
    # DEBUG: Log config values
    logger.info(f" Config check:")
    logger.info(f" Enabled: {config.web_harvester_enabled}")
    logger.info(f" API Key Present: {config.scrapingbee_api_key is not None}")
    logger.info(f" Tier1 timeout: {config.web_harvester_tier1_timeout}")
    logger.info(f" Tier2 timeout: {config.web_harvester_tier2_timeout}")
        
    # Check if enabled
    if not config.web_harvester_enabled:
        logger.info("Web harvester disabled, skipping")
        return {"web_harvest_results": []}
    
    # Get profiles from state
    unified_profile = state.get("unified_profile")
    if not unified_profile:
        logger.warning("No unified profile found, skipping enrichment")
        return {"web_harvest_results": []}
    
    platforms = unified_profile.platforms if unified_profile else []
    if not platforms:
        logger.warning("No platforms to enrich")
        return {"web_harvest_results": []}
    
    logger.info(f"Enriching {len(platforms)} profiles")
    
    # Initialize harvester
    harvester = WebHarvester(
        scrapingbee_api_key=config.scrapingbee_api_key,
        tier1_timeout=config.web_harvester_tier1_timeout,
        tier2_timeout=config.web_harvester_tier2_timeout,
        rate_limit=config.web_harvester_rate_limit,
        max_retries=config.web_harvester_max_retries,
        user_agent=config.web_harvester_user_agent
    )
    
    # Enrich profiles
    enriched_platforms = harvester.enrich_profiles(platforms)
    
    # Update unified profile with enriched data
    unified_profile.platforms = enriched_platforms
    unified_profile.update_platform_count()
    
    # Calculate enrichment stats
    enriched_count = sum(1 for p in enriched_platforms if p.get("enriched"))
    
    # Update quality metrics
    unified_profile.calculate_data_quality_metrics()

    
    # Get harvester stats
    harvester_stats = harvester.get_stats()
    
    logger.info(f" Web harvesting complete:")
    logger.info(f" Enriched: {enriched_count}/{len(platforms)} profiles")
    logger.info(f" Tier 1 success: {harvester_stats['tier1_success']}")
    logger.info(f" Tier 2 success: {harvester_stats['tier2_success']}")
    logger.info(f" API success: {harvester_stats.get('api_success', 0)}")
    logger.info(f" Failures: {harvester_stats.get('failures', 0)}")
    logger.info(f" ScrapingBee credits used: {harvester_stats['scrapingbee_credits_used']}")
    
    return {
        "unified_profile": unified_profile,
        "web_harvest_results": enriched_platforms,
        "web_harvest_stats": harvester_stats
    }