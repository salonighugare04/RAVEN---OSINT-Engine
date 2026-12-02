from typing import Dict, Any
import logging

from ..state import AgentState

logger = logging.getLogger(__name__)


def gather_node(state: AgentState) -> Dict[str, Any]:
    """
    Gather: Collect results AND populate batch_searches for batch mode
    """
    logger.info(" Gather: Collecting results")
    
    tool_results = state.get("tool_results", [])
    jobs_completed = state.get("jobs_completed", [])
    jobs_failed = state.get("jobs_failed", [])
    batch_mode = state.get("batch_mode", False)
    
    # Calculate statistics
    total_results = 0
    valid_confidences = []
    
    for r in tool_results:
        if hasattr(r, 'results') and r.results:
            total_results += len(r.results)
        if hasattr(r, 'confidence_score'):
            valid_confidences.append(r.confidence_score)
    
    avg_confidence = (
        sum(valid_confidences) / len(valid_confidences)
        if valid_confidences else 0.0
    )
    
    logger.info(
        f"Gathered {len(tool_results)} tool results: "
        f"{total_results} total findings, "
        f"avg confidence {avg_confidence:.0%}"
    )
    
    warnings = []
    if len(jobs_failed) > len(jobs_completed):
        warnings.append(
            f"More jobs failed ({len(jobs_failed)}) than succeeded ({len(jobs_completed)})"
        )
    
    if not tool_results:
        warnings.append("No tool results collected")
    
    debug_info = {
        "gather": {
            "tool_results_count": len(tool_results),
            "total_findings": total_results,
            "average_confidence": avg_confidence,
            "jobs_completed": len(jobs_completed),
            "jobs_failed": len(jobs_failed)
        }
    }
    
    return_state = {
        "warnings": warnings,
        "debug_info": {**state.get("debug_info", {}), **debug_info},
        "batch_mode": state.get("batch_mode"),
        "batch_id": state.get("batch_id"),
        "usernames": state.get("usernames"),
        "batch_index": state.get("batch_index"),
    }
    
    # CRITICAL: If batch mode, add this search to batch_searches
    if batch_mode:
        logger.info(f" Batch mode: Adding search result to batch_searches")
        
        unified_profile = state.get("unified_profile")
        user_input = state.get("user_input")
        
        search_result = {
            "search_username": user_input.username if user_input else "unknown",
            "profile": unified_profile,
            "execution_time": state.get("execution_time", 0),
            "validation_result": {}
        }
        
        batch_searches = state.get("batch_searches", [])
        batch_searches.append(search_result)
        
        usernames = state.get("usernames", [])
        logger.info(f" Added to batch_searches: {len(batch_searches)}/{len(usernames)}")
        
        return_state["batch_searches"] = batch_searches
    
    return return_state