"""
Decision Node - Determines whether to continue or finish
BATCH-AWARE: Handles batch completion
✨ FIXED: Respects max_iterations properly
"""
from typing import Dict, Any, Literal
import logging

from ..state import AgentState
from ..schemas.critic_assessment import ValidationStatus

logger = logging.getLogger(__name__)


def decision_node(state: AgentState) -> Dict[str, Any]:
    """
    Decision: Whether to continue iterating or finish
    
     KEY LOGIC:
    - Respects max_iterations FIRST
    - Only finishes when reaching max OR clear convergence
    - Deep search mode gets full iterations
    """
    
    batch_mode = state.get("batch_mode", False)
    usernames = state.get("usernames", [])
    batch_index = state.get("batch_index", 0)
    batch_searches = state.get("batch_searches", [])
    current_username = state.get("current_username")
    current_iteration = state.get("current_iteration", 0)
    max_iterations = state.get("user_input", {}).max_iterations or 1
    
    logger.info(f"Decision Node: batch_mode={batch_mode}, iteration={current_iteration}")

    # In batch mode: Always save current result and continue to next username
    if batch_mode:
        refined_profile = state.get("refined_profile", {})
        
        # Save this search result
        batch_searches.append({
            "username": current_username,
            "status": "completed",
            "refined_profile": refined_profile,
            "executive_summary": state.get("executive_summary", {}),
            "batch_index": batch_index
        })
        
        logger.info(f"Saved search {batch_index + 1}/{len(usernames)}: {current_username}")
        
        # Check if more usernames to process
        next_batch_index = batch_index + 1
        
        if next_batch_index < len(usernames):
            logger.info(f"Continue to next batch username: {next_batch_index + 1}/{len(usernames)}")
            return {
                "should_continue": True,
                "batch_index": next_batch_index,
                "batch_searches": batch_searches,
                "decision": "continue_batch",
                "current_iteration": 0  # Reset iteration for new username
            }
        else:
            logger.info(f"All batch searches complete. Moving to combiner")
            return {
                "should_continue": False,
                "batch_searches": batch_searches,
                "decision": "batch_complete",
                "current_iteration": current_iteration
            }
    
    # Single mode: Check iterations
    logger.info(f"Single mode: iteration {current_iteration}/{max_iterations}")
    
    if current_iteration >= max_iterations:
        logger.info("Max iterations reached")
        return {
            "should_continue": False,
            "decision": "finish",
            "current_iteration": current_iteration
        }
    
    logger.info("Continuing iteration")
    return {
        "should_continue": True,
        "decision": "continue",
        "current_iteration": current_iteration
    }


def should_continue(state) -> Literal["continue", "finish", "batch_complete"]:
    decision = state.get("decision", "finish")
    
    if decision == "continue" or decision == "continue_batch":
        return "continue"
    elif decision == "batch_complete":
        return "batch_complete"
    else:
        return "finish"