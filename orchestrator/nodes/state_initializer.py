from typing import Dict, Any
import logging
import uuid
from datetime import datetime
from ..state import AgentState

logger = logging.getLogger(__name__)


def state_initializer_node(state: AgentState) -> Dict[str, Any]:
    
    logger.info("State Initializer: Processing user input")
    
    user_input = state.get("user_input")
    
    # Check if already initialized (continuation)
    if state.get("batch_mode") is not None:
        logger.info("Continuation: Preserving batch state")
        return {
            "batch_mode": state.get("batch_mode"),
            "batch_id": state.get("batch_id"),
            "usernames": state.get("usernames"),
            "batch_index": state.get("batch_index"),
            "batch_searches": state.get("batch_searches", [])
        }
    
    # First run - initialize
    usernames = user_input.get_all_usernames()
    is_batch = len(usernames) > 1
    
    if is_batch:
        batch_id = f"batch_{uuid.uuid4().hex[:8]}"
        logger.info(f"Batch mode detected: {len(usernames)} usernames")
        logger.info(f"Usernames: {usernames}")
        logger.info(f"Batch ID: {batch_id}")
    else:
        batch_id = None
        logger.info(f"Single search mode: {usernames[0]}")
    
    return {
        "batch_mode": is_batch,
        "batch_id": batch_id,
        "usernames": usernames,
        "batch_index": 0,
        "batch_searches": [],
        "current_username": usernames[0] if usernames else None
    }