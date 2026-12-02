from typing import Dict, Any
import logging
from datetime import datetime

from ..state import AgentState
from ..schemas.final_report import FinalReport, ExecutionSummary
from ..schemas.critic_assessment import CriticAssessment, ValidationStatus


logger = logging.getLogger(__name__)


def report_generator_node(state: AgentState) -> Dict[str, Any]: 
    """
    Report Generator: Create final formatted report from REFINED data only
    
     KEY: Uses refined_profile (cleaned, deduplicated, tiered)
    NOT unified_profile (noisy, unfiltered)
    
    Responsibilities:
    1. Use refined profile data
    2. Build ExecutionSummary from state
    3. Generate findings from tiered results
    4. Create FinalReport object
    5. Save to disk
    """
    logger.info(" Report Generator: Creating final report from REFINED data")
    
    user_input = state["user_input"]
    
    # CRITICAL: Use refined_profile, NOT unified_profile
    refined_profile = state.get("refined_profile")
    unified_profile = state.get("unified_profile") # Keep for reference
    
    critic_assessment = state.get("critic_assessment")
    tool_results = state.get("tool_results", [])
    profile_clusters = state.get("profile_clusters", [])
    
    entity_summary = state.get("entity_resolution_summary", {})
    if isinstance(entity_summary, str):
        entity_summary = {"summary": entity_summary}

    entity_recommendations = state.get("entity_recomendations", [])
    geolocation = state.get("geolocation_data", {})

    # ========================================
    # SAFETY CHECK: Has refinement happened?
    # ========================================
    
    if not refined_profile:
        logger.warning(" No refined profile found! Using fallback...")
        refined_profile = _create_fallback_refined_profile(unified_profile)
    
    # Build execution summary
    execution = _build_execution_summary(state, tool_results)
    
    # If no critic assessment, create a default one
    if not critic_assessment:
        critic_assessment = _create_default_assessment(refined_profile)
    
    # ========================================
    # GENERATE FINDINGS FROM REFINED DATA ONLY
    # ========================================
    
    findings_summary = _generate_findings_summary(refined_profile, critic_assessment)
    key_findings = _generate_key_findings(refined_profile, critic_assessment, tool_results)
    warnings = state.get("warnings", [])
    warnings.extend(_generate_warnings(refined_profile, critic_assessment))
    next_steps = _generate_next_steps(refined_profile, critic_assessment)
    
    # Create report ID
    username = user_input.username or user_input.email or "search" 
    safe_username = "".join(c for c in username if c.isalnum() or c in ['_', '-'])
    safe_username = safe_username[:50]
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_id = f"{safe_username}_{timestamp}"

    # ========================================
    # BUILD FINAL REPORT WITH REFINED DATA
    # ========================================
    
    final_report = FinalReport(
        report_id=report_id,
        generated_at=datetime.now(),
        user_input=user_input,
        
        # Use refined profile (filtered platforms)
        profile={
            "search_username": user_input.username,
            "search_email": user_input.email,
            "platforms": refined_profile.get("strong_matches", []), # Only STRONG matches
            "platforms_by_tier": refined_profile.get("tier_summary", {}),
            "overall_confidence": refined_profile.get("adjusted_confidence", 0.0),
            "platform_count": refined_profile.get("final_count", 0),
            
            # Metadata about processing
            "processing_info": {
                "original_count": refined_profile.get("original_count", 0),
                "noise_removed": refined_profile.get("noise_removed", 0),
                "duplicates_removed": refined_profile.get("duplicates_removed", 0),
            },
            
            # All data available for investigators
            "all_tiers": {
                "strong_matches": len(refined_profile.get("strong_matches", [])),
                "possible_matches": len(refined_profile.get("possible_matches", [])),
                "needs_review": len(refined_profile.get("needs_review", [])),
            }
        },
        
        validation=critic_assessment,
        execution=execution,
        
        findings_summary=findings_summary,
        key_findings=key_findings,
        warnings=list(set(warnings)),
        next_steps=next_steps,

        geolocation=geolocation,
        entity_resolution_summary=entity_summary,
        entity_recommendations=entity_recommendations if entity_recommendations else [],

        include_raw_data=user_input.save_raw,
        raw_tool_outputs={
            result.tool_name: {
                "tool_name": result.tool_name,
                "confidence_score": result.confidence_score,
                "execution_time": result.execution_time,
                "results": result.results,
                "errors": result.errors,
                "metadata": result.metadata,
            }
            for result in tool_results
        } if user_input.save_raw else None
    )
    
    # Save report
    from ..config import get_config
    config = get_config()
    
    try:
        saved_files = final_report.save(
            str(config.output.output_dir),
            formats=user_input.report_format
        )
        
        logger.info(f" Report saved to {len(saved_files)} files:")
        for file in saved_files:
            logger.info(f" {file}")
    
    except Exception as e:
        logger.error(f"Failed to save report: {e}", exc_info=True)
        warnings.append(f"Failed to save report: {e}")
    
    logger.info(f" Report generation complete")
    logger.info(f" Final profiles shown: {refined_profile.get('final_count', 0)}")
    logger.info(f" Strong matches: {len(refined_profile.get('strong_matches', []))}")
    logger.info(f" Possible matches: {len(refined_profile.get('possible_matches', []))}")
    logger.info(f" Noise removed: {refined_profile.get('noise_removed', 0)}")
    
    return {
        "final_report": final_report,
        "execution_summary": execution,
        "warnings": warnings
    }


def _create_fallback_refined_profile(unified_profile) -> Dict:
    """Create fallback refined profile if refinement didn't run"""
    
    if not unified_profile or not hasattr(unified_profile, 'platforms'):
        return {
            "original_count": 0,
            "noise_removed": 0,
            "duplicates_removed": 0,
            "final_count": 0,
            "adjusted_confidence": 0.0,
            "strong_matches": [],
            "possible_matches": [],
            "needs_review": [],
            "tier_summary": {}
        }
    
    # Simple fallback: treat all enriched + high confidence as strong
    strong = [
        p for p in unified_profile.platforms 
        if p.get("confidence", 0) >= 0.85 and p.get("enriched", False)
    ]
    possible = [
        p for p in unified_profile.platforms 
        if 0.65 <= p.get("confidence", 0) < 0.85
    ]
    
    logger.warning(" Using fallback refinement (output_refinement_node may have been skipped)")
    
    return {
        "original_count": len(unified_profile.platforms),
        "noise_removed": 0,
        "duplicates_removed": 0,
        "final_count": len(strong) + len(possible),
        "adjusted_confidence": unified_profile.overall_confidence if hasattr(unified_profile, 'overall_confidence') else 0.0,
        "strong_matches": strong,
        "possible_matches": possible,
        "needs_review": [],
        "tier_summary": {
            "strong_match": len(strong),
            "possible_match": len(possible),
            "needs_review": 0,
            "noise": 0
        }
    }


def _build_execution_summary(state: AgentState, tool_results: list) -> ExecutionSummary: 
    """Build execution summary from state"""
    jobs_completed = state.get("jobs_completed", [])
    jobs_failed = state.get("jobs_failed", [])
    
    # Calculate execution time
    started_at = state.get("started_at")
    execution_time = (datetime.now() - started_at).total_seconds() if started_at else 0
    
    # Build tool results map
    tool_results_map = {}
    tools_used = []
    
    for result in tool_results:
        tool_name = result.tool_name
        tools_used.append(tool_name)
        
        tool_results_map[tool_name] = {
            "status": "success" if result.is_successful() else "failed",
            "time": result.execution_time,
            "result_count": len(result.results) if hasattr(result, 'results') else 0,
            "confidence": result.confidence_score if hasattr(result, 'confidence_score') else 0
        }
    
    # Calculate parallel efficiency
    total_tool_time = sum(r.execution_time for r in tool_results if hasattr(r, 'execution_time'))
    parallel_efficiency = (total_tool_time / execution_time) if execution_time > 0 else 0
    parallel_efficiency = min(parallel_efficiency / len(tool_results), 1.0) if tool_results else 0
    
    return ExecutionSummary(
        total_tools_executed=len(tool_results),
        successful_tools=len(jobs_completed),
        failed_tools=len(jobs_failed),
        skipped_tools=0,
        total_execution_time=execution_time,
        parallel_efficiency=parallel_efficiency,
        tools_used=list(set(tools_used)),
        tool_results=tool_results_map
    )


def _create_default_assessment(refined_profile) -> CriticAssessment: 
    """Create default assessment when Critic didn't run"""
    
    confidence = refined_profile.get("adjusted_confidence", 0.5)
    
    return CriticAssessment(
        overall_status=ValidationStatus.REVIEW,
        original_confidence=confidence,
        adjusted_confidence=confidence,
        confidence_delta=0.0,
        summary=f"Profile refined through deduplication and tiering. {refined_profile.get('final_count', 0)} verified profiles identified."
    )


def _generate_findings_summary(refined_profile, critic_assessment) -> str:
    """Generate human-readable summary from REFINED data"""
    
    final_count = refined_profile.get("final_count", 0)
    noise_removed = refined_profile.get("noise_removed", 0)
    dedup_removed = refined_profile.get("duplicates_removed", 0)
    
    if final_count == 0:
        return "No verified profiles found after data refinement."
    
    summary_parts = [
        f"Found {final_count} verified platform profiles after processing."
    ]
    
    # Data quality metrics
    if noise_removed > 0 or dedup_removed > 0:
        summary_parts.append(
            f"Removed {noise_removed} noise entries and {dedup_removed} duplicates during refinement."
        )
    
    # Tier breakdown
    strong = len(refined_profile.get("strong_matches", []))
    possible = len(refined_profile.get("possible_matches", []))
    review = len(refined_profile.get("needs_review", []))
    
    if strong > 0:
        summary_parts.append(f"{strong} profiles have strong confidence (≥85%, enriched).")
    if possible > 0:
        summary_parts.append(f"{possible} profiles require verification (medium confidence).")
    if review > 0:
        summary_parts.append(f"{review} profiles need manual review (lower confidence).")
    
    # Confidence
    confidence = refined_profile.get("adjusted_confidence", 0)
    summary_parts.append(f"Overall adjusted confidence: {confidence:.0%}")
    
    # Validation
    if critic_assessment:
        summary_parts.append(f"Evidence assessment: {critic_assessment.summary}")
    
    return " ".join(summary_parts)


def _generate_key_findings(refined_profile, critic_assessment, tool_results) -> list:
    """Generate key findings from REFINED data ONLY"""
    
    findings = []
    
    final_count = refined_profile.get("final_count", 0)
    noise_removed = refined_profile.get("noise_removed", 0)
    dedup_removed = refined_profile.get("duplicates_removed", 0)
    
    # Main finding
    strong = len(refined_profile.get("strong_matches", []))
    if strong > 0:
        findings.append(f" {strong} STRONG matches identified (high confidence, enriched)")
    
    possible = len(refined_profile.get("possible_matches", []))
    if possible > 0:
        findings.append(f" {possible} POSSIBLE matches (medium confidence, needs verification)")
    
    review = len(refined_profile.get("needs_review", []))
    if review > 0:
        findings.append(f" {review} profiles need manual review (lower confidence)")
    
    # Data quality
    if noise_removed > 0:
        findings.append(f" Removed {noise_removed} noise entries (generic pages, 404s)")
    
    if dedup_removed > 0:
        findings.append(f" Deduplicated {dedup_removed} duplicate profiles")
    
    # Tools used
    tools_used = list(set(r.tool_name for r in tool_results if hasattr(r, 'tool_name')))
    if tools_used:
        findings.append(f" Data collected from {len(tools_used)} tools: {', '.join(tools_used[:3])}")
    
    # Confidence
    confidence = refined_profile.get("adjusted_confidence", 0)
    findings.append(f" Adjusted confidence: {confidence:.0%} (realistic, not inflated)")
    
    return findings


def _generate_warnings(refined_profile, critic_assessment) -> list:
    """Generate warnings from REFINED data"""
    warnings = []
    
    final_count = refined_profile.get("final_count", 0)
    
    if final_count == 0:
        warnings.append("No verified profiles found - results may be incomplete")
        return warnings
    
    # Low strong matches
    strong = len(refined_profile.get("strong_matches", []))
    if strong < 3 and final_count > 5:
        warnings.append(f"Only {strong} STRONG matches found - most profiles need verification")
    
    # Many needing review
    review = len(refined_profile.get("needs_review", []))
    if review > final_count * 0.5:
        warnings.append("Many profiles flagged for manual review - reliability uncertain")
    
    # Critic conflicts
    if critic_assessment and hasattr(critic_assessment, 'conflict_count') and critic_assessment.conflict_count > 2:
        warnings.append(f"{critic_assessment.conflict_count} conflicts detected - see validation section")
    
    return warnings


def _generate_next_steps(refined_profile, critic_assessment) -> list:
    """Generate next steps for investigators"""
    
    steps = []
    
    strong = len(refined_profile.get("strong_matches", []))
    possible = len(refined_profile.get("possible_matches", []))
    review = len(refined_profile.get("needs_review", []))
    
    # Prioritized steps
    if strong > 0:
        steps.append(f"Focus verification on {strong} STRONG matches")
    
    if possible > 0:
        steps.append(f"Investigate {possible} POSSIBLE matches with additional tools")
    
    if review > 0:
        steps.append(f"Manually review {review} flagged profiles")
    
    # Cross-reference
    if (strong + possible) > 0:
        steps.append("Cross-reference matched profiles with known associates")
    
    # Additional research
    steps.append("Use specialized tools for social media deep-dive (e.g., Shodan for IPs)")
    
    # Recommendations from critic
    if critic_assessment and hasattr(critic_assessment, 'recommendations'):
        for rec in critic_assessment.recommendations[:2]:
            if rec not in steps:
                steps.append(rec)
    
    return steps[:5]