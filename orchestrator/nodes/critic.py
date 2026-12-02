from typing import Dict, Any, List
import logging
import time
from dataclasses import asdict, is_dataclass

from .. state import AgentState, log_llm_call
from ..schemas. unified_profile import UnifiedProfile
from ..schemas.critic_assessment import (
    CriticAssessment,
    ValidationStatus,
    EvidenceConflict,
    ConflictType,
    PlatformAssessment
)
from ..llm.provider import create_llm_provider
from .. llm.prompts import CriticPrompts
from ..config import get_config


logger = logging. getLogger(__name__)


def critic_node(state: AgentState) -> Dict[str, Any]:
    """
    Critic: LLM-powered evidence validation and conflict detection.
    
    Responsibilities:
    1. Cross-validate evidence from multiple sources
    2. Detect conflicts (age mismatch, location contradictions, etc.)
    3. Assess confidence of each platform profile
    4. Adjust overall confidence based on evidence quality
    5. Provide recommendations for manual verification
    6. 🆕 DETECT PLATEAU (no improvement across iterations)
    
    Args:
        state: Current agent state
    
    Returns:
        State updates with critic_assessment
    """
    logger.info(" Critic: Validating evidence and detecting conflicts")
    
    profile = state. get("unified_profile")
    tool_results = state.get("tool_results", [])
    
    if not profile:
        logger. warning("No profile to validate")
        return {
            "critic_assessment": CriticAssessment(
                overall_status=ValidationStatus.INSUFFICIENT,
                original_confidence=0.0,
                adjusted_confidence=0.0,
                confidence_delta=0.0,
                summary="No profile data to validate"
            )
        }
    
    # Convert tool results to dicts ( FIXED: Handle both dataclass and Pydantic)
    tool_results_dicts = []
    for r in tool_results: 
        if hasattr(r, 'model_dump'):
            # Pydantic model
            tool_results_dicts.append(r.model_dump())
        elif is_dataclass(r):
            # Dataclass
            tool_results_dicts. append(asdict(r))
        elif hasattr(r, '__dict__'):
            # Regular object
            tool_results_dicts.append(r.__dict__)
        else:
            # Already a dict
            tool_results_dicts.append(r)
    
    # Build prompt for LLM
    prompt = CriticPrompts.validation_prompt(
        profile=profile. model_dump(),
        tool_results=tool_results_dicts
    )
    
    # Get LLM assessment
    config = get_config()
    llm_provider = create_llm_provider(config.llm)
    
    start_time = time.time()
    
    try:
        # Request structured JSON output
        assessment_data = llm_provider.generate_structured(
            prompt,
            model=config.llm.critic_model
        )
        
        llm_duration = time.time() - start_time
        
        logger.info(f" Critic assessment received in {llm_duration:.2f}s")
        logger.info(f" Status: {assessment_data.get('overall_status', 'N/A')}")
        logger.info(f" Adjusted confidence: {assessment_data.get('adjusted_confidence', 0):.0%}")
        
    except Exception as e:
        logger. error(f"Critic LLM call failed: {e}", exc_info=True)
        
        # Fallback: Use rule-based validation
        logger.warning("Falling back to rule-based validation")
        assessment_data = _fallback_validation(profile, tool_results)
        llm_duration = 0
    
    # Build CriticAssessment object
    try: 
        assessment = _build_critic_assessment(assessment_data, profile, llm_duration)
    except Exception as e:
        logger.error(f"Failed to build CriticAssessment: {e}", exc_info=True)
        assessment = _fallback_assessment(profile)
    
    # ========================================================================
    # 🆕 PLATEAU DETECTION: Track confidence history
    # ========================================================================
    confidence_history = state.get("confidence_history", [])
    current_confidence = round(assessment.adjusted_confidence, 2)
    confidence_history.append(current_confidence)
    
    # Check for plateau (same confidence for 2+ iterations)
    plateau_detected = False
    if len(confidence_history) >= 2:
        # Check if last 2 confidences are identical (within 2%)
        last_two = confidence_history[-2:]
        confidence_diff = abs(last_two[1] - last_two[0])
        
        if confidence_diff <= 0.02: # Within 2% = plateau
            logger.warning(f" PLATEAU DETECTED: Confidence unchanged ({current_confidence:.0%}) for {len(last_two)} iterations")
            plateau_detected = True
            
            # Force status to ACCEPTED if confidence is decent
            if current_confidence >= 0.75:
                assessment.overall_status = ValidationStatus.ACCEPTED
                logger.info(" → Promoting status to ACCEPTED (plateau at good confidence)")
            
            # Add recommendation
            if "Confidence plateau detected" not in assessment.recommendations:
                assessment.recommendations.insert(0, f"Confidence plateau at {current_confidence:.0%} - no further improvement expected")
    
    # ========================================================================
    # 🆕 TRACK CONFLICTS FOR ITERATION DETECTION
    # ========================================================================
    current_conflict_ids = {
        f"{c.conflict_type. value}_{len(c.affected_platforms)}"
        for c in assessment.conflicts
    }
    previous_conflict_ids = state.get("previous_conflict_ids", set())
    
    # Check if same conflicts detected again
    conflicts_unchanged = False
    if previous_conflict_ids and current_conflict_ids == previous_conflict_ids:
        logger.warning(" Same conflicts detected again - conflicts may not be resolvable")
        conflicts_unchanged = True
        
        # Add recommendation about persistent conflicts
        if "Conflicts persist across iterations" not in assessment.recommendations:
            assessment.recommendations.insert(0, "Conflicts persist across iterations - manual review recommended")
    
    # ========================================================================
    # 🆕 FORCE FINISH FLAG (if both plateau + conflicts unchanged)
    # ========================================================================
    force_finish = plateau_detected and conflicts_unchanged
    if force_finish:
        logger. warning(" FORCE FINISH: Plateau + unchanged conflicts = no point continuing")
        # Upgrade status to prevent further iterations
        if assessment.overall_status == ValidationStatus.REVIEW:
            assessment.overall_status = ValidationStatus.ACCEPTED
            logger.info(" → Forcing ACCEPTED status to prevent infinite loop")
    
    # Log LLM interaction
    llm_log = log_llm_call(
        state,
        "critic",
        prompt,
        str(assessment_data),
        llm_duration
    )
    
    logger.info(
        f" Critic validation complete: {assessment. overall_status.value}, "
        f"{assessment.adjusted_confidence:.0%} confidence "
        f"({assessment.conflict_count} conflicts)"
    )
    
    # 🆕 RETURN WITH ALL TRACKING DATA
    return {
        "critic_assessment": assessment,
        "previous_conflict_ids": current_conflict_ids, # Track conflicts
        "confidence_history": confidence_history, # Track confidence progression
        "plateau_detected": plateau_detected, # Flag for decision node
        "force_finish": force_finish, # Emergency stop flag
        **llm_log
    }


def _build_critic_assessment(
    data: Dict[str, Any],
    profile: UnifiedProfile,
    llm_duration: float
) -> CriticAssessment: 
    """Build CriticAssessment from LLM output"""
    
    # Parse overall status
    status_str = data. get("overall_status", "review").lower()
    status_map = {
        "accepted": ValidationStatus.ACCEPTED,
        "review": ValidationStatus.REVIEW,
        "rejected": ValidationStatus.REJECTED,
        "insufficient": ValidationStatus.INSUFFICIENT
    }
    overall_status = status_map.get(status_str, ValidationStatus.REVIEW)
    
    # Parse conflicts
    conflicts = []
    for conflict_data in data.get("conflicts", []):
        try:
            # Parse conflict type
            conflict_type_str = conflict_data. get("type", "low_quality_source")
            conflict_type_map = {
                "age_mismatch": ConflictType.AGE_MISMATCH,
                "location_mismatch": ConflictType. LOCATION_MISMATCH,
                "name_mismatch": ConflictType.NAME_MISMATCH,
                "bio_contradiction": ConflictType.BIO_CONTRADICTION,
                "duplicate_profile": ConflictType.DUPLICATE_PROFILE,
                "low_quality_source": ConflictType.LOW_QUALITY_SOURCE
            }
            conflict_type = conflict_type_map.get(conflict_type_str, ConflictType.LOW_QUALITY_SOURCE)
            
            conflicts.append(EvidenceConflict(
                conflict_type=conflict_type,
                description=conflict_data.get("description", "Conflict detected"),
                severity=conflict_data.get("severity", 0.5),
                affected_platforms=conflict_data.get("affected_platforms", []),
                evidence_a=conflict_data.get("evidence_a", {}),
                evidence_b=conflict_data.get("evidence_b", {})
            ))
        except Exception as e:
            logger.warning(f"Failed to parse conflict: {e}")
    
    # Parse platform assessments
    platform_assessments = []
    for platform_data in data.get("platform_assessments", []):
        try:
            # Parse status
            platform_status_str = platform_data.get("status", "review").lower()
            platform_status = status_map.get(platform_status_str, ValidationStatus.REVIEW)
            
            # Get confidence values
            original_conf = platform_data.get("original_confidence", 0.5)
            adjusted_conf = platform_data.get("confidence", original_conf)
            
            platform_assessments.append(PlatformAssessment(
                platform=platform_data.get("platform", "Unknown"),
                url=platform_data.get("url", ""),
                original_confidence=original_conf,
                adjusted_confidence=adjusted_conf,
                status=platform_status,
                reasoning=platform_data.get("reasoning", "No reasoning provided"),
                supporting_signals=platform_data.get("supporting_signals", []),
                contradicting_signals=platform_data.get("contradicting_signals", [])
            ))
        except Exception as e: 
            logger.warning(f"Failed to parse platform assessment: {e}")
    
    # Calculate confidence delta
    original_confidence = profile. overall_confidence
    adjusted_confidence = data.get("adjusted_confidence", original_confidence)
    confidence_delta = adjusted_confidence - original_confidence
    
    # Parse recommendations
    recommendations = data.get("recommendations", [])
    if not isinstance(recommendations, list):
        recommendations = []
    
    # Create assessment
    assessment = CriticAssessment(
        overall_status=overall_status,
        original_confidence=original_confidence,
        adjusted_confidence=adjusted_confidence,
        confidence_delta=confidence_delta,
        platform_assessments=platform_assessments,
        conflicts=conflicts,
        conflict_count=len(conflicts),
        summary=data. get("summary", "Evidence validated"),
        recommendations=recommendations,
        validation_duration=llm_duration
    )
    
    return assessment


def _fallback_validation(profile: UnifiedProfile, tool_results: List) -> Dict[str, Any]:
    """Rule-based fallback validation"""
    logger.info("Using rule-based validation")
    
    original_confidence = profile.overall_confidence
    adjusted_confidence = original_confidence
    conflicts = []
    
    # Check for cross-validation
    cross_validated = len([p for p in profile.platforms if ',' in p.get('tool', '')])
    total_platforms = len(profile.platforms)
    
    if cross_validated == 0 and total_platforms > 5:
        conflicts.append({
            "type": "low_quality_source",
            "description": "No platforms were cross-validated by multiple tools",
            "severity": 0.3,
            "affected_platforms": [],
            "evidence_a": {},
            "evidence_b": {}
        })
        adjusted_confidence *= 0.9 # Reduce confidence by 10%
    
    # Check for sufficient data
    if total_platforms < 3:
        conflicts.append({
            "type": "low_quality_source",
            "description": f"Only {total_platforms} platforms found",
            "severity": 0.5,
            "affected_platforms": [],
            "evidence_a": {},
            "evidence_b": {}
        })
        adjusted_confidence *= 0.8
    
    # Determine status
    if adjusted_confidence >= 0.7:
        status = "accepted"
    elif adjusted_confidence >= 0.4:
        status = "review"
    else:
        status = "rejected"
    
    return {
        "overall_status": status,
        "adjusted_confidence": adjusted_confidence,
        "conflicts": conflicts,
        "platform_assessments": [],
        "summary": f"Rule-based validation: {total_platforms} platforms, {cross_validated} cross-validated",
        "recommendations": [
            "Manually verify low-confidence platforms",
            "Try additional OSINT tools for more coverage"
        ]
    }


def _fallback_assessment(profile: UnifiedProfile) -> CriticAssessment:
    """Create minimal fallback assessment"""
    return CriticAssessment(
        overall_status=ValidationStatus.REVIEW,
        original_confidence=profile. overall_confidence,
        adjusted_confidence=profile.overall_confidence,
        confidence_delta=0.0,
        summary="Automated validation (Critic unavailable)",
        recommendations=["Manual verification recommended"]
    )