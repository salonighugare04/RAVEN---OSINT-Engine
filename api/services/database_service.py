"""
Database Service - Save results asynchronously
"""
import logging
from database import (
    SessionLocal,
    InvestigationRepository,
    ProfileRepository,
    ClaimRepository,
    ReportRepository,
)

logger = logging.getLogger(__name__)
import logging
logger = logging.getLogger(__name__)

async def save_investigation_to_db(search_result: dict) -> str:
    """Save investigation to database (async background task)"""
    
    logger.info(" DATABASE SAVE STARTED") # ← Add this line
    
    db = SessionLocal()
    
    try:
        # ... rest of code ...
        logger.info(f" DATABASE SAVE COMPLETE: {investigation.id}")
        return investigation.id
    
    except Exception as e:
        logger.error(f" DATABASE SAVE FAILED: {e}", exc_info=True)
        return None
    
    finally:
        db.close()

# In api/services/database_service.py

# In api/services/database_service.py

async def save_investigation_to_db(data: dict):
    """Save investigation to database"""
    
    logger.info(" Background: Saving investigation to PostgreSQL...")
    
    try:
        db = SessionLocal()
        
        from database.repository import InvestigationRepository
        from orchestrator.schemas.user_input import UserInput
        
        # Extract data
        user_input = data.get("user_input", {})
        refined_profile = data.get("refined_profile", {})
        executive_summary = data.get("executive_summary", "")
        execution_time = data.get("execution_time", 0)
        json_path = data.get("json_export_path", "")
        pdf_path = data.get("pdf_report_path", "")
        
        # ✅ FIX: Convert UserInput Pydantic model to dict
        if isinstance(user_input, UserInput):
            logger.info(" Converting UserInput Pydantic model to dict")
            user_input = user_input.dict() if hasattr(user_input, 'dict') else user_input.model_dump()
        
        # ✅ Handle executive_summary as string
        if isinstance(executive_summary, str):
            summary_text = executive_summary
        elif isinstance(executive_summary, dict):
            summary_text = executive_summary.get("summary", "")
        else:
            summary_text = str(executive_summary)
        
        # Create investigation
        investigation = InvestigationRepository.create(
            db,
            username=user_input.get("username", "unknown"),
            email=user_input.get("email"),
            phone=user_input.get("phone"),
            search_summary=summary_text,
            execution_time=execution_time,
            confidence=refined_profile.get("adjusted_confidence", 0),
            json_export_path=json_path,
            pdf_report_path=pdf_path
        )
        
        logger.info(f"Created investigation: {investigation.id}")
        
        # Extract and save profiles
        profiles_to_save = (
            refined_profile.get("strong_matches", []) +
            refined_profile.get("possible_matches", []) +
            refined_profile.get("weak_matches", []) +
            refined_profile.get("needs_review", [])
        )
        
        profile_count = 0
        for profile in profiles_to_save:
            try:
                from database.repository import ProfileRepository
                
                ProfileRepository.create(
                    db,
                    investigation_id=investigation.id,
                    platform=profile.get("platform", "unknown"),
                    username=profile.get("username", "unknown"),
                    url=profile.get("url", ""),
                    confidence=profile.get("confidence", 0),
                    profile_data=profile
                )
                profile_count += 1
            except Exception as e:
                logger.warning(f"Failed to save profile: {e}")
        
        logger.info(f"Created {profile_count} profiles")
        
        investigation.profile_count = profile_count
        db.commit()
        
        from database.repository import ReportRepository
        
        report = ReportRepository.create(
            db,
            investigation_id=investigation.id,
            report_type="investigation",
            content=summary_text,
            json_export_path=json_path,
            pdf_report_path=pdf_path
        )
        
        logger.info(f"Created report: {report.id}")
        logger.info(f" Investigation saved to DB: {investigation.id}")
        
        db.close()
        return True
    
    except Exception as e:
        logger.error(f" Database save failed: {e}", exc_info=True)
        return False