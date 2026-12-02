"""
Database Node - Save investigation results to PostgreSQL
"""
import logging
from typing import Dict, Any
from sqlalchemy.orm import Session

from ..state import AgentState
from ..database import (
    SessionLocal,
    InvestigationRepository,
    ProfileRepository,
    ClaimRepository,
    ReportRepository,
)

logger = logging.getLogger(__name__)


def database_node(state: AgentState) -> Dict[str, Any]:
    """Save investigation results to database"""
    
    logger.info(" Database Node: Saving investigation to PostgreSQL")
    
    db: Session = SessionLocal()
    
    try:
        user_input = state.get("user_input")
        refined_profile = state.get("refined_profile", {})
        executive_summary = state.get("executive_summary", {})
        
        search_id = state.get("search_id")
        
        # 1. Create/Update Investigation
        investigation = InvestigationRepository.create(
            db,
            username=user_input.username,
            email=user_input.email,
            search_mode=user_input.mode
        )
        
        logger.info(f" Created investigation: {investigation.id}")
        
        # 2. Update with results
        InvestigationRepository.update_results(
            db,
            investigation_id=investigation.id,
            total_platforms=refined_profile.get('original_count', 0),
            noise_removed=refined_profile.get('noise_removed', 0),
            duplicates_removed=refined_profile.get('duplicates_removed', 0),
            final_count=refined_profile.get('final_count', 0),
            original_conf=refined_profile.get('original_confidence', 0),
            adjusted_conf=refined_profile.get('adjusted_confidence', 0),
            execution_time=state.get('execution_time', 0)
        )
        
        # 3. Save Profiles
        all_profiles = (
            refined_profile.get('strong_matches', []) +
            refined_profile.get('possible_matches', []) +
            refined_profile.get('needs_review', [])
        )
        
        # Add tier info
        for p in refined_profile.get('strong_matches', []):
            p['tier'] = 'strong_match'
        for p in refined_profile.get('possible_matches', []):
            p['tier'] = 'possible_match'
        for p in refined_profile.get('needs_review', []):
            p['tier'] = 'needs_review'
        
        ProfileRepository.create_batch(db, investigation.id, all_profiles)
        logger.info(f" Saved {len(all_profiles)} profiles")
        
        # 4. Save Claims
        claims_data = []
        for claim in executive_summary.get('key_claims', []):
            claims_data.append({
                'claim': claim.get('claim'),
                'type': 'identity' if 'identity' in claim.get('claim', '').lower() else 'professional',
                'confidence': claim.get('confidence'),
                'evidence_count': claim.get('evidence_count'),
                'proof_platforms': claim.get('proof_platforms', []),
                'urls': claim.get('urls', [])
            })
        
        if claims_data:
            ClaimRepository.create_batch(db, investigation.id, claims_data)
            logger.info(f" Saved {len(claims_data)} claims")
        
        # 5. Save Report
        ReportRepository.create(
            db,
            investigation_id=investigation.id,
            executive_summary=executive_summary.get('narrative', ''),
            findings_summary=state.get('findings_summary', ''),
            json_path=state.get('json_export_path', ''),
            pdf_path=state.get('pdf_report_path', ''),
            text_path='',
            watermark=executive_summary.get('watermark', '')
        )
        
        logger.info(f" Database save complete: {investigation.id}")
        
        return {
            "investigation_id": investigation.id,
            "database_saved": True
        }
    
    except Exception as e:
        logger.error(f" Database save failed: {e}", exc_info=True)
        return {
            "investigation_id": None,
            "database_saved": False,
            "error": str(e)
        }
    
    finally:
        db.close()