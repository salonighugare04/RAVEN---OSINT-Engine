"""
Batch Search Routes - FIXED
POST /api/v1/batch/search - Create batch search
GET /api/v1/batch/{batch_id}/status - Get batch status
GET /api/v1/batch/{batch_id}/results - Get combined results
"""
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
from pydantic import BaseModel, Field
from typing import List, Optional
import logging
import uuid
from datetime import datetime
from api.routes.auth import get_current_user
from main import RAVEN
from orchestrator.schemas.user_input import UserInput, SearchMode

router = APIRouter()
logger = logging.getLogger(__name__)

active_batches: dict = {}


class BatchSearchRequest(BaseModel):
    """Batch search request"""
    usernames: List[str] = Field(..., min_items=1, max_items=100)
    search_mode: str = "balanced"
    report_format: List[str] = ["json", "text", "pdf"]


def run_batch_search_background(batch_id: str, usernames: List[str], search_mode: str, user_id: str):
    """
    ✨ FIXED: Run ALL searches under ONE batch
    
    Collects results for ALL usernames, then combines into 1 report
    """
    
    logger.info(f"\n{'='*80}")
    logger.info(f"🔄 BATCH SEARCH STARTED: {batch_id}")
    logger.info(f"{'='*80}")
    logger.info(f"   📋 Usernames: {usernames}")
    logger.info(f"   🔍 Total: {len(usernames)}")
    logger.info(f"   📊 Mode: {search_mode}")
    
    active_batches[batch_id]["status"] = "running"
    active_batches[batch_id]["started_at"] = datetime.now()
    
    all_results = {}
    successful = 0
    failed = 0
    
    try:
        raven = RAVEN()
        
        for idx, username in enumerate(usernames):
            logger.info(f"\n{'='*80}")
            logger.info(f"🔍 BATCH SEARCH #{idx + 1}/{len(usernames)}: {username}")
            logger.info(f"{'='*80}")
            
            # Update progress
            active_batches[batch_id]["progress"] = {
                "current": idx + 1,
                "total": len(usernames),
                "percentage": int((idx + 1) / len(usernames) * 100),
                "current_username": username
            }
            
            try:
                # Run individual search
                logger.info(f"   ▶️ Starting search...")
                result = raven.search(
                    username=username,
                    search_mode=search_mode,
                    timeout=600
                )
                
                all_results[username] = {
                    "status": "completed",
                    "username": username,
                    "data": result,
                    "platforms_found": result.get("refined_profile", {}).get("final_count", 0),
                    "confidence": result.get("refined_profile", {}).get("adjusted_confidence", 0)
                }
                
                successful += 1
                logger.info(f"   ✅ Completed: {username}")
                logger.info(f"      Platforms: {all_results[username]['platforms_found']}")
                logger.info(f"      Confidence: {all_results[username]['confidence']:.2%}")
            
            except Exception as e:
                logger.error(f"   ❌ Failed: {username}")
                logger.error(f"      Error: {str(e)}")
                
                all_results[username] = {
                    "status": "failed",
                    "username": username,
                    "error": str(e)
                }
                
                failed += 1
        
        # ✨ COMBINE ALL RESULTS INTO SINGLE BATCH REPORT
        logger.info(f"\n{'='*80}")
        logger.info(f"📊 COMBINING RESULTS...")
        logger.info(f"{'='*80}")
        
        combined_results = _combine_batch_results(all_results)
        
        active_batches[batch_id]["status"] = "completed"
        active_batches[batch_id]["results"] = combined_results
        active_batches[batch_id]["completed_at"] = datetime.now()
        
        # Save batch report
        _save_batch_report(batch_id, combined_results)
        
        logger.info(f"\n✅ BATCH COMPLETE: {batch_id}")
        logger.info(f"   ✓ Successful: {successful}")
        logger.info(f"   ✗ Failed: {failed}")
        logger.info(f"   📊 Combined profiles: {combined_results['summary']['total_profiles']}")
        logger.info(f"   💯 Average confidence: {combined_results['summary']['average_confidence']:.2%}")
    
    except Exception as e:
        logger.error(f"\n❌ BATCH FAILED: {batch_id}")
        logger.error(f"   Error: {str(e)}")
        active_batches[batch_id]["status"] = "failed"
        active_batches[batch_id]["error"] = str(e)


def _combine_batch_results(all_results: dict) -> dict:
    """
    ✨ FIXED: Properly combine all search results into ONE report
    """
    
    logger.info("   🔀 Merging all profiles...")
    
    all_profiles = []
    all_claims = []
    total_confidence = 0
    successful_count = 0
    
    # Aggregate data from all searches
    for username, result in all_results.items():
        if result["status"] != "completed":
            continue
        
        successful_count += 1
        data = result["data"]
        refined_profile = data.get("refined_profile", {})
        
        # Collect profiles with source username
        profiles = (
            refined_profile.get("strong_matches", []) +
            refined_profile.get("possible_matches", []) +
            refined_profile.get("needs_review", [])
        )
        
        for profile in profiles:
            profile["source_username"] = username
            profile["batch_index"] = list(all_results.keys()).index(username)
        
        all_profiles.extend(profiles)
        
        # Collect claims
        claims = data.get("executive_summary", {}).get("key_claims", [])
        for claim in claims:
            claim["source_username"] = username
        all_claims.extend(claims)
        
        total_confidence += refined_profile.get("adjusted_confidence", 0)
    
    batch_confidence = (total_confidence / successful_count) if successful_count > 0 else 0
    
    logger.info(f"      ✓ Total profiles: {len(all_profiles)}")
    logger.info(f"      ✓ Total claims: {len(all_claims)}")
    logger.info(f"      ✓ Average confidence: {batch_confidence:.2%}")
    
    combined = {
        "batch_metadata": {
            "total_searches": len(all_results),
            "successful": successful_count,
            "failed": len([r for r in all_results.values() if r["status"] == "failed"]),
            "created_at": datetime.now().isoformat()
        },
        "summary": {
            "total_searches": len(all_results),
            "successful_searches": successful_count,
            "failed_searches": len([r for r in all_results.values() if r["status"] == "failed"]),
            "total_profiles": len(all_profiles),
            "average_confidence": batch_confidence,
            "unique_usernames": len(set(p.get("source_username") for p in all_profiles)),
            "all_usernames": list(all_results.keys())
        },
        "profiles": all_profiles,
        "claims": all_claims,
        "individual_results": all_results,
        "network_graph": _build_network_graph(all_profiles),
        "cross_platform_analysis": _analyze_cross_platform(all_profiles, list(all_results.keys()))
    }
    
    return combined


def _build_network_graph(profiles: List[dict]) -> dict:
    """Build network visualization data"""
    
    nodes = []
    edges = []
    seen_nodes = set()
    
    # User nodes
    for profile in profiles:
        username = profile.get("source_username", "Unknown")
        
        if username not in seen_nodes:
            nodes.append({
                "id": f"user_{username}",
                "label": username,
                "type": "user",
                "color": "#667eea",
                "size": 35
            })
            seen_nodes.add(username)
    
    # Platform nodes and edges
    platform_map = {}
    for profile in profiles:
        platform = profile.get("platform", "Unknown")
        username = profile.get("source_username", "Unknown")
        confidence = profile.get("confidence", 0)
        
        if platform not in platform_map:
            platform_map[platform] = {"seen": False, "count": 0}
            nodes.append({
                "id": f"platform_{platform}",
                "label": platform,
                "type": "platform",
                "color": "#4ade80" if confidence > 0.7 else "#fbbf24",
                "size": 25
            })
        
        platform_map[platform]["count"] += 1
        
        # Edge
        edges.append({
            "source": f"user_{username}",
            "target": f"platform_{platform}",
            "weight": confidence,
            "label": f"{confidence:.0%}"
        })
    
    return {"nodes": nodes, "edges": edges, "layout": "force-directed"}


def _analyze_cross_platform(profiles: List[dict], usernames: List[str]) -> dict:
    """Analyze cross-platform connections"""
    
    # Find platforms used by multiple usernames
    platform_usage = {}
    
    for profile in profiles:
        platform = profile.get("platform")
        username = profile.get("source_username")
        
        if platform not in platform_usage:
            platform_usage[platform] = set()
        
        platform_usage[platform].add(username)
    
    # Find shared platforms
    shared_platforms = {
        platform: list(users)
        for platform, users in platform_usage.items()
        if len(users) > 1
    }
    
    return {
        "platform_distribution": platform_usage,
        "shared_platforms": shared_platforms,
        "unique_to_each": {
            username: [
                p for p, users in platform_usage.items()
                if username in users and len(users) == 1
            ]
            for username in usernames
        }
    }


def _save_batch_report(batch_id: str, combined_results: dict):
    """Save batch report to files"""
    
    from orchestrator.config import get_config
    import json
    
    config = get_config()
    output_dir = Path(config.output.output_dir)
    
    # Save JSON
    json_path = output_dir / f"batch_{batch_id}.json"
    with open(json_path, 'w') as f:
        json.dump(combined_results, f, indent=2, default=str)
    
    logger.info(f"   💾 Batch report saved: {json_path}")


@router.post("/batch/search")
async def create_batch_search(
    request: BatchSearchRequest,
    background_tasks: BackgroundTasks,
    user_id: str = Depends(get_current_user)
):
    """
    ✨ FIXED: Create batch search for multiple usernames
    
    All searches run under ONE batch_id
    Results combined into ONE report
    """
    
    logger.info(f"\n📋 Batch search request")
    logger.info(f"   Usernames: {request.usernames}")
    logger.info(f"   Total: {len(request.usernames)}")
    
    if len(request.usernames) == 0:
        raise HTTPException(status_code=400, detail="At least 1 username required")
    
    if len(request.usernames) > 100:
        raise HTTPException(status_code=400, detail="Maximum 100 usernames per batch")
    
    # Remove duplicates
    usernames = list(set(request.usernames))
    
    # Create batch
    batch_id = f"batch_{uuid.uuid4().hex[:12]}"
    
    active_batches[batch_id] = {
        "batch_id": batch_id,
        "user_id": user_id,
        "usernames": usernames,
        "status": "queued",
        "total": len(usernames),
        "progress": {"current": 0, "total": len(usernames), "percentage": 0, "current_username": None},
        "results": None,
        "created_at": datetime.now(),
        "started_at": None,
        "completed_at": None
    }
    
    # Queue ONE background task for entire batch
    background_tasks.add_task(
        run_batch_search_background,
        batch_id,
        usernames,
        request.search_mode,
        user_id
    )
    
    logger.info(f"✅ Batch created: {batch_id}")
    
    return {
        "batch_id": batch_id,
        "total_searches": len(usernames),
        "usernames": usernames,
        "status": "queued",
        "estimated_time": len(usernames) * 120,
        "message": f"Batch search queued for {len(usernames)} usernames - will combine into 1 report"
    }


@router.get("/batch/{batch_id}/status")
async def get_batch_status(batch_id: str, user_id: str = Depends(get_current_user)):
    """Get batch progress"""
    
    if batch_id not in active_batches:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    batch = active_batches[batch_id]
    
    if batch["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    return {
        "batch_id": batch_id,
        "status": batch["status"],
        "progress": batch["progress"],
        "total": batch["total"],
        "message": f"Processing {batch['progress']['current']}/{batch['total']} searches..."
    }


@router.get("/batch/{batch_id}/results")
async def get_batch_results(batch_id: str, user_id: str = Depends(get_current_user)):
    """Get combined batch results"""
    
    if batch_id not in active_batches:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    batch = active_batches[batch_id]
    
    if batch["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    
    if batch["status"] != "completed":
        raise HTTPException(status_code=202, detail="Batch still processing")
    
    return {
        "batch_id": batch_id,
        "status": "completed",
        "results": batch["results"]
    }