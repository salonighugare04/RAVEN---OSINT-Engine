"""
Status Routes
GET /api/v1/search/{search_id}/status - Get search status
"""
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from fastapi import APIRouter, HTTPException
import logging
from datetime import datetime, timedelta

from api.models import StatusResponse, ProgressData
from api.routes.search import active_searches


router = APIRouter()
logger = logging.getLogger(__name__)


@router.get("/search/{search_id}/status", response_model=StatusResponse)
async def get_search_status(search_id: str):
    """
    Get current status of a search
    
    Use this endpoint to poll for progress updates
    """
    
    if search_id not in active_searches:
        raise HTTPException(status_code=404, detail="Search not found")
    
    search_data = active_searches[search_id]
    
    # Calculate estimated completion
    estimated_completion = None
    if search_data["status"] == "running":
        # Rough estimate based on progress
        progress_pct = search_data["progress"]["percentage"]
        if progress_pct > 0:
            elapsed = (datetime.now() - search_data["started_at"]).total_seconds()
            total_estimated = (elapsed / progress_pct) * 100
            remaining = total_estimated - elapsed
            estimated_completion = datetime.now() + timedelta(seconds=remaining)
    
    return StatusResponse(
        search_id=search_id,
        status=search_data["status"],
        progress=ProgressData(
            current_phase=search_data["progress"]["current_phase"],
            percentage=search_data["progress"]["percentage"],
            current_tool=search_data["progress"]. get("current_tool"),
            message=search_data["progress"]["message"]
        ),
        started_at=search_data["started_at"],
        estimated_completion=estimated_completion
    )