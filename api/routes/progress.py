"""
Progress Routes - Real-time search progress tracking
GET /api/v1/progress/{search_id} - Get progress snapshot
GET /api/v1/progress/{search_id}/stream - Server-Sent Events stream
GET /api/v1/progress/batch/{batch_id} - Get batch progress
"""
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import StreamingResponse
import logging
import json
import asyncio
from typing import AsyncGenerator, Optional
from datetime import datetime

from api.routes.auth import get_current_user
from api.routes.search import active_searches

router = APIRouter(prefix="/progress", tags=["progress"])
logger = logging.getLogger(__name__)


# ==================== Helpers ====================

def calculate_eta(started_at: Optional[datetime], progress_pct: int) -> Optional[int]:
    """Calculate estimated time remaining in seconds"""
    
    if not started_at or progress_pct <= 0:
        return None
    
    try:
        elapsed = (datetime.utcnow() - started_at).total_seconds()
        
        if progress_pct > 0:
            total_estimated = (elapsed / progress_pct) * 100
            remaining = max(0, total_estimated - elapsed)
            return int(remaining)
    
    except Exception as e:
        logger.warning(f"ETA calculation error: {e}")
    
    return None


def format_progress_response(search_data: dict, search_id: str) -> dict:
    """Format standardized progress response"""
    
    progress = search_data.get("progress", {})
    started_at = search_data.get("started_at")
    progress_pct = progress.get("percentage", 0)
    
    return {
        "search_id": search_id,
        "status": search_data.get("status", "unknown"),
        "percentage": progress_pct,
        "phase": progress.get("current_phase", "initializing"),
        "message": progress.get("message", "Processing..."),
        "eta_seconds": calculate_eta(started_at, progress_pct),
        "started_at": started_at.isoformat() if started_at else None,
        "timestamp": datetime.utcnow().isoformat(),
        "is_batch": search_data.get("is_batch", False)
    }


# ==================== Routes ====================

@router.get("/{search_id}")
async def get_progress(
    search_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get current progress snapshot of a search
    
    Returns:
    - status: queued, running, completed, failed
    - percentage: 0-100
    - phase: current processing phase
    - message: human-readable status
    - eta_seconds: estimated seconds remaining
    
    Example:
    GET /api/v1/progress/search_nasa_xyz123
    """
    
    logger.info(f"📊 Progress check: {search_id}, user={current_user['username']}")
    
    if search_id not in active_searches:
        logger.warning(f"Search not found: {search_id}")
        raise HTTPException(
            status_code=404,
            detail=f"Search '{search_id}' not found"
        )
    
    search_data = active_searches[search_id]
    
    # Verify ownership
    if search_data.get("user_id") != current_user["user_id"]:
        logger.warning(f"Unauthorized access: {search_id}")
        raise HTTPException(
            status_code=403,
            detail="You don't have permission to view this search"
        )
    
    logger.info(f"✅ Progress: {search_id} - {search_data.get('status')}")
    
    return format_progress_response(search_data, search_id)


@router.get("/{search_id}/stream")
async def stream_progress(
    search_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Stream live progress updates via Server-Sent Events (SSE)
    
    Frontend subscribes and receives real-time updates every 1-2 seconds.
    
    Event format:
    {
        "type": "progress",
        "search_id": "search_xyz",
        "percentage": 45,
        "phase": "tool_execution",
        "message": "Running Sherlock...",
        "eta_seconds": 120
    }
    
    Example (JavaScript):
    const eventSource = new EventSource('/api/v1/progress/search_xyz/stream');
    eventSource.onmessage = (event) => {
        const data = JSON.parse(event.data);
        console.log(`Progress: ${data.percentage}%`);
    };
    """
    
    logger.info(f"📡 Stream opened: {search_id}, user={current_user['username']}")
    
    if search_id not in active_searches:
        logger.warning(f"Stream: Search not found: {search_id}")
        raise HTTPException(
            status_code=404,
            detail=f"Search '{search_id}' not found"
        )
    
    search_data = active_searches[search_id]
    
    # Verify ownership
    if search_data.get("user_id") != current_user["user_id"]:
        logger.warning(f"Stream: Unauthorized access: {search_id}")
        raise HTTPException(
            status_code=403,
            detail="You don't have permission to stream this search"
        )
    
    async def event_generator() -> AsyncGenerator[str, None]:
        """Generate SSE progress events"""
        
        last_state = None
        consecutive_unchanged = 0
        max_unchanged_cycles = 300  # 10 min timeout (300 * 2s)
        
        try:
            while True:
                # Check if search still exists
                if search_id not in active_searches:
                    logger.info(f"Stream: Search removed: {search_id}")
                    yield f"data: {json.dumps({'type': 'complete'})}\n\n"
                    break
                
                search = active_searches[search_id]
                current_state = {
                    "status": search.get("status"),
                    "progress": search.get("progress", {})
                }
                
                # Send only on changes
                if current_state != last_state:
                    consecutive_unchanged = 0
                    
                    event_data = {
                        "type": "progress",
                        **format_progress_response(search, search_id)
                    }
                    
                    yield f"data: {json.dumps(event_data)}\n\n"
                    last_state = current_state
                    
                    logger.debug(f"Stream update: {search_id} - {current_state['status']}")
                    
                    # Complete if finished
                    if current_state["status"] in ["completed", "failed"]:
                        logger.info(f"Stream: Search finished: {search_id} - {current_state['status']}")
                        break
                
                else:
                    consecutive_unchanged += 1
                    
                    # Timeout check
                    if consecutive_unchanged > max_unchanged_cycles:
                        logger.warning(f"Stream: Timeout - no updates for 10 min: {search_id}")
                        yield f"data: {json.dumps({'type': 'timeout', 'message': 'Stream timeout'})}\n\n"
                        break
                
                # Poll every 2 seconds
                await asyncio.sleep(2)
        
        except asyncio.CancelledError:
            logger.info(f"Stream: Client disconnected: {search_id}")
        except Exception as e:
            logger.error(f"Stream error: {e}", exc_info=True)
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"
    
    logger.info(f"✅ Stream started: {search_id}")
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.get("/batch/{batch_id}")
async def get_batch_progress(
    batch_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get progress of all searches in a batch
    
    Returns:
    - total_searches: number of searches in batch
    - completed_searches: number finished
    - percentage: overall completion %
    - current_username: username being processed
    - searches: list of individual search progress
    
    Example:
    GET /api/v1/progress/batch/batch_abc123
    """
    
    logger.info(f"📊 Batch progress: {batch_id}, user={current_user['username']}")
    
    # Find all searches in batch
    batch_searches = [
        (sid, s) for sid, s in active_searches.items()
        if s.get("batch_id") == batch_id
    ]
    
    if not batch_searches:
        logger.warning(f"Batch not found: {batch_id}")
        raise HTTPException(
            status_code=404,
            detail=f"Batch '{batch_id}' not found"
        )
    
    # Verify ownership
    if batch_searches[0][1].get("user_id") != current_user["user_id"]:
        logger.warning(f"Unauthorized batch access: {batch_id}")
        raise HTTPException(
            status_code=403,
            detail="You don't have permission to view this batch"
        )
    
    # Calculate batch stats
    total = len(batch_searches)
    completed = sum(1 for _, s in batch_searches if s.get("status") == "completed")
    failed = sum(1 for _, s in batch_searches if s.get("status") == "failed")
    running = sum(1 for _, s in batch_searches if s.get("status") == "running")
    
    percentage = int((completed / total * 100) if total > 0 else 0)
    
    # Find current (first running or last)
    current_search = None
    for _, search in batch_searches:
        if search.get("status") == "running":
            current_search = search
            break
    
    if not current_search and batch_searches:
        current_search = batch_searches[-1][1]
    
    response = {
        "batch_id": batch_id,
        "total_searches": total,
        "completed_searches": completed,
        "failed_searches": failed,
        "running_searches": running,
        "percentage": percentage,
        "current_username": current_search.get("username") if current_search else None,
        "message": f"Processing {completed}/{total} searches... {running} running",
        "searches": [
            {
                "search_id": sid,
                "username": s.get("username"),
                "status": s.get("status"),
                "percentage": s.get("progress", {}).get("percentage", 0)
            }
            for sid, s in batch_searches
        ]
    }
    
    logger.info(f"✅ Batch progress: {completed}/{total} complete")
    
    return response