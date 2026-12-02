"""
LLM-Powered Entity Matching using Claude/Ollama
"""
import logging
import json
from typing import List, Dict, Optional
import time

from ..llm.provider import create_llm_provider
from ..llm.entity_resolution_prompts import EntityResolutionPrompts
from ..config import get_config

logger = logging.getLogger(__name__)


class LLMMatcher:
    """LLM-powered entity matching"""
    
    def __init__(self):
        self.config = get_config()
        self.llm = create_llm_provider(self.config.llm)
    
    def deduplicate_profiles(self, profiles: List[Dict], username: str) -> Dict:
        """Use LLM to deduplicate profiles"""
        
        logger.info(f" LLM Deduplication: Analyzing {len(profiles)} profiles for {username}")
        
        # Safe defaults
        safe_response = {
            "definite_matches": [],
            "possible_matches": [],
            "definite_different": list(range(len(profiles))),
            "overall_assessment": "Analysis complete",
            "error": None
        }
        
        if len(profiles) < 2:
            logger.info(" Only 1 profile, skipping LLM")
            return safe_response
        
        prompt = EntityResolutionPrompts.deduplicate_profiles_prompt(profiles, username)
        
        try:
            start_time = time.time()
            
            response = self.llm.generate_structured(
                prompt,
                model=self.config.llm.critic_model
            )
            
            duration = time.time() - start_time
            
            # Validate response
            if not response:
                logger.warning(" LLM returned empty response")
                return safe_response
            
            # Validate indices in response
            for match_list in [response.get("definite_matches", []), 
                              response.get("possible_matches", [])]:
                for match in match_list:
                    indices = match.get("group", [])
                    if any(i >= len(profiles) or i < 0 for i in indices):
                        logger.warning(f" Invalid indices in LLM response: {indices} (max: {len(profiles)-1})")
                        match["group"] = [i for i in indices if 0 <= i < len(profiles)]
            
            logger.info(f" LLM response received in {duration:.2f}s")
            logger.info(f" Assessment: {response.get('overall_assessment', 'N/A')}")
            
            return response
        
        except Exception as e:
            logger.error(f" LLM deduplication failed: {e}", exc_info=True)
            safe_response["error"] = str(e)
            return safe_response
    
    def link_profiles(self, primary: Dict, candidates: List[Dict]) -> Dict:
        """
        Use LLM to check if primary profile matches any candidates
        
        Returns:
        {
            "matched_profile_index": 1 or None,
            "confidence": 0.95,
            "reasoning": "..."
        }
        """
        
        logger.info(f" LLM Linking: Matching {primary.get('platform')} profile")
        
        prompt = EntityResolutionPrompts.entity_linking_prompt(primary, candidates)
        
        try:
            start_time = time.time()
            
            response = self.llm.generate_structured(
                prompt,
                model=self.config.llm.critic_model
            )
            
            duration = time.time() - start_time
            
            logger.info(f" LLM linking in {duration:.2f}s")
            
            return response
        
        except Exception as e:
            logger.error(f" LLM linking failed: {e}", exc_info=True)
            return {
                "error": str(e),
                "matched": False,
                "confidence": 0.0
            }


def apply_llm_matching(profiles: List[Dict], username: str) -> Dict:
    """Convenience function"""
    matcher = LLMMatcher()
    return matcher.deduplicate_profiles(profiles, username)