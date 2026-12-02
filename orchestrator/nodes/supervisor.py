from typing import Dict, Any, List
import logging
import time

from ..state import AgentState, log_llm_call
from ..schemas.tool_job import ToolJob, ToolName
from ..schemas.user_input import SearchMode, UserInput
from ..llm.provider import create_llm_provider
from ..llm.prompts import SupervisorPrompts
from ..config import get_config

logger = logging.getLogger(__name__)


def supervisor_node(state: AgentState) -> Dict[str, Any]:
    """
    Supervisor: LLM-powered tool selection and orchestration
    
    BATCH-AWARE:
    - If batch_mode: Process current username from batch
    - If single: Process as normal
    """
    
    # CRITICAL: Get user_input FIRST
    user_input = state.get("user_input")
    batch_mode = state.get("batch_mode", False)
    usernames = state.get("usernames", [])
    batch_index = state.get("batch_index", 0)
    batch_searches = state.get("batch_searches", [])
    current_iteration = state.get("current_iteration", 0)
    
    logger.info(f"Supervisor: batch_mode={batch_mode}, iteration={current_iteration}")
    
    if batch_mode:
        logger.info(f" Batch info:")
        logger.info(f" batch_index: {batch_index}")
        logger.info(f" usernames total: {len(usernames)}")
        logger.info(f" usernames: {usernames}")
        
        # Check if batch_index is valid
        if batch_index >= len(usernames):
            logger.info(f"All {len(usernames)} batch searches completed")
            return {
                "tool_jobs": [],
                "supervisor_plan": {"status": "batch_complete"},
                "should_continue": False
            }
        
        # Get current username
        current_username = usernames[batch_index]
        logger.info(f" Batch processing: {batch_index + 1}/{len(usernames)} - {current_username}")
        
        # Create UserInput copy for this iteration
        search_input = UserInput(
            username=current_username,
            email=user_input.email,
            phone=user_input.phone,
            mode=user_input.mode,
            timeout=user_input.timeout,
            max_parallel=user_input.max_parallel,
            max_iterations=user_input.max_iterations,
            report_format=user_input.report_format
        )
    
    else:
        search_input = user_input
        current_username = user_input.username
        logger.info(f"Single search: {current_username}")
    
    # ========================================
    # GET AVAILABLE TOOLS
    # ========================================
    available_tools = get_available_tools(search_input)
    
    if not available_tools:
        logger.warning("No tools available for given identifiers")
        return {
            "tool_jobs": [],
            "supervisor_plan": {"error": "No applicable tools"},
            "warnings": ["No tools can run with provided identifiers"]
        }
    
    # ========================================
    # CHECK COMMON USERNAMES
    # ========================================
    COMMON_USERNAMES = ["john", "jane", "user", "test", "admin", "guest"]
    
    if user_input.username and user_input.username.lower() in COMMON_USERNAMES:
        logger.warning(f" Common username detected: '{user_input.username}'")
        
        jobs = [
            ToolJob.create_maigret_job(
                username=user_input.username,
                timeout=user_input.timeout or 120,
                priority=10
            ),
            ToolJob.create_sherlock_job(
                username=user_input.username,
                timeout=user_input.timeout or 60,
                priority=10
            )
        ]
        
        return {
            "tool_jobs": jobs,
            "supervisor_plan": {
                "warning": f"Common username may yield ambiguous results",
                "tools_selected": ["sherlock", "maigret"]
            },
            "warnings": [f"Common username '{user_input.username}' - results may be ambiguous"]
        }
    
    # ========================================
    # BUILD LLM PROMPT
    # ========================================
    prompt = SupervisorPrompts.tool_selection_prompt(
        user_input=user_input.model_dump(),
        available_tools=available_tools
    )
    
    config = get_config()
    llm_provider = create_llm_provider(config.llm)
    
    start_time = time.time()
    
    try:
        decision = llm_provider.generate_structured(
            prompt,
            model=config.llm.supervisor_model
        )
        
        llm_duration = time.time() - start_time
        
        logger.info(f" Supervisor decision in {llm_duration:.2f}s")
        logger.info(f" Tools: {decision.get('tools_to_run', [])}")
        
    except Exception as e:
        logger.error(f"LLM call failed: {e}", exc_info=True)
        logger.warning("Falling back to rule-based selection")
        
        decision = _fallback_tool_selection(user_input, available_tools)
        llm_duration = 0
    
    # ========================================
    # ENSURE KEY TOOLS ARE INCLUDED
    # ========================================
    tools_to_run = decision.get("tools_to_run", [])
    
    if user_input.username and "maigret" not in [t.lower() for t in tools_to_run]:
        logger.info(" Adding Maigret for comprehensive profile data")
        tools_to_run.append("maigret")
    
    if user_input.username and "social_analyzer" not in [t.lower() for t in tools_to_run]:
        logger.info(" Adding Social Analyzer for profile enrichment")
        tools_to_run.append("social_analyzer")
    
    decision["tools_to_run"] = tools_to_run
    
    # ========================================
    # CREATE TOOL JOBS
    # ========================================
    tool_jobs = create_tool_jobs(available_tools, search_input)
    
    supervisor_plan = {
        "iteration": current_iteration,
        "batch_mode": batch_mode,
        "current_username": current_username,
        "batch_index": batch_index if batch_mode else None,
        "tools_selected": [job.tool_name for job in tool_jobs],
        "job_count": len(tool_jobs),
        "reasoning": decision.get("reasoning", ""),
        "parallel_groups": decision.get("parallel_groups", []),
        "estimated_time": decision.get("estimated_time", 60),
        "llm_duration": llm_duration
    }
    
    logger.info(f"Created {len(tool_jobs)} jobs for {current_username}")
    
    return {
        "tool_jobs": tool_jobs,
        "supervisor_plan": supervisor_plan,
        "current_iteration": current_iteration + 1,
        "current_username": current_username,
        "batch_mode": batch_mode,
        "batch_index": batch_index,
        "batch_searches": batch_searches,
        "usernames": usernames
    }


def get_available_tools(user_input) -> List[str]:
    """Determine which tools can run with given identifiers"""
    available = []
    
    if user_input.username:
        available.extend([
            ToolName.SHERLOCK.value,
            ToolName.MAIGRET.value,
            ToolName.SOCIAL_ANALYZER.value
        ])
    
    if user_input.email:
        available.extend([
            ToolName.HOLEHE.value,
            ToolName.GHUNT.value
        ])
    
    return list(set(available))


def _fallback_tool_selection(user_input, available_tools: List[str]) -> Dict[str, Any]:
    """Rule-based fallback when LLM fails"""
    logger.info("Using rule-based tool selection")
    
    tools_to_run = []
    mode = user_input.mode
    
    if mode == SearchMode.FAST:
        tools_to_run = [
            tool for tool in available_tools 
            if tool in [ToolName.SHERLOCK.value, ToolName.HOLEHE.value]
        ]
    elif mode == SearchMode.BALANCED:
        tools_to_run = [
            tool for tool in available_tools 
            if tool != ToolName.SOCIAL_ANALYZER.value
        ]
    elif mode == SearchMode.DEEP:
        tools_to_run = available_tools.copy()
    
    parallel_groups = []
    fast_tools = [t for t in tools_to_run if t in [ToolName.SHERLOCK.value, ToolName.HOLEHE.value]]
    slow_tools = [t for t in tools_to_run if t not in fast_tools]
    
    if fast_tools:
        parallel_groups.append(fast_tools)
    if slow_tools:
        parallel_groups.append(slow_tools)
    
    estimated_time = 60 if fast_tools else 0
    if slow_tools:
        estimated_time = max(estimated_time, 180)
    
    return {
        "tools_to_run": tools_to_run,
        "reasoning": f"Rule-based selection for {mode.value} mode",
        "parallel_groups": parallel_groups,
        "estimated_time": estimated_time
    }


def create_tool_jobs(available_tools: List[str], user_input) -> List[ToolJob]:
    """Create ToolJob objects from supervisor decision"""
    jobs = []
    
    for tool_name in available_tools:
        try:
            if tool_name == ToolName.SHERLOCK.value and user_input.username:
                jobs.append(ToolJob.create_sherlock_job(
                    user_input.username,
                    timeout=user_input.timeout or 60,
                    priority=10
                ))
            elif tool_name == ToolName.MAIGRET.value and user_input.username:
                jobs.append(ToolJob.create_maigret_job(
                    user_input.username,
                    timeout=user_input.timeout or 180,
                    priority=9
                ))
            elif tool_name == ToolName.SOCIAL_ANALYZER.value and user_input.username:
                jobs.append(ToolJob.create_social_analyzer_job(
                    user_input.username,
                    timeout=user_input.timeout or 300,
                    priority=8
                ))
            elif tool_name == ToolName.HOLEHE.value and user_input.email:
                jobs.append(ToolJob.create_holehe_job(
                    user_input.email,
                    timeout=user_input.timeout or 60,
                    priority=10
                ))
            elif tool_name == ToolName.GHUNT.value and user_input.email:
                jobs.append(ToolJob.create_ghunt_job(
                    user_input.email,
                    timeout=user_input.timeout or 120,
                    priority=9
                ))
        except Exception as e:
            logger.error(f"Failed to create job for {tool_name}: {e}")
    
    return jobs