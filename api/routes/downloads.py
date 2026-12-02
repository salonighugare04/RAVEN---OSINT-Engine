"""
Downloads Routes - PDF reports and visualization data
GET /api/v1/downloads/{search_id}/pdf - Download PDF report
GET /api/v1/downloads/{search_id}/visualization - Get visualization JSON
GET /api/v1/downloads/batch/{batch_id} - Download batch as ZIP
"""
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import FileResponse, StreamingResponse
import logging
import zipfile
import io
import json
from datetime import datetime

from api.routes.auth import get_current_user
from api.routes.search import active_searches
from orchestrator.config import get_config

router = APIRouter(prefix="/downloads", tags=["downloads"])
logger = logging.getLogger(__name__)


def get_latest_visualization_json(search_id: str) -> Path:
    """
    ✅ FIX: Get the correct visualization JSON file
    
    Searches for: *_visualization_*.json (not regular report files)
    """
    config = get_config()
    output_dir = Path(config.output.output_dir)
    
    # Get search username from search_id for pattern matching
    # search_id format: "search_sushiljadhav04_5446e12b"
    parts = search_id.split('_')
    if len(parts) >= 2:
        username = parts[1]  # Extract "sushiljadhav04"
        
        # Look for visualization files: *_visualization_*.json
        viz_files = sorted(
            output_dir.glob(f"{username}_visualization_*.json"),
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )
        
        if viz_files:
            logger.info(f"✅ Found visualization file: {viz_files[0]}")
            return viz_files[0]
    
    # Fallback: search all visualization files
    viz_files = sorted(
        output_dir.glob("*_visualization_*.json"),
        key=lambda x: x.stat().st_mtime,
        reverse=True
    )
    
    if viz_files:
        logger.info(f"✅ Found visualization file (fallback): {viz_files[0]}")
        return viz_files[0]
    
    return None


def get_pdf_file(search_id: str) -> Path:
    """
    ✅ FIX: Get the PDF report file
    
    Searches for: *_report_*.pdf
    """
    config = get_config()
    output_dir = Path(config.output.output_dir)
    
    # Get search username from search_id
    parts = search_id.split('_')
    if len(parts) >= 2:
        username = parts[1]
        
        # Look for PDF files: *_report_*.pdf
        pdf_files = sorted(
            output_dir.glob(f"{username}_report_*.pdf"),
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )
        
        if pdf_files:
            logger.info(f"✅ Found PDF file: {pdf_files[0]}")
            return pdf_files[0]
    
    # Fallback: search all PDFs
    pdf_files = sorted(
        output_dir.glob("*_report_*.pdf"),
        key=lambda x: x.stat().st_mtime,
        reverse=True
    )
    
    if pdf_files:
        logger.info(f"✅ Found PDF file (fallback): {pdf_files[0]}")
        return pdf_files[0]
    
    return None


# ==================== PDF DOWNLOAD ====================

@router.get("/{search_id}/pdf")
async def download_pdf_report(
    search_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Download PDF report
    
    ✅ FIXED: Now looks for *_report_*.pdf files
    """
    
    logger.info(f"📥 PDF download: {search_id}, user={current_user['username']}")
    
    if search_id not in active_searches:
        raise HTTPException(status_code=404, detail="Search not found")
    
    search = active_searches[search_id]
    
    if search.get("user_id") != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    if search.get("status") != "completed":
        raise HTTPException(status_code=202, detail="Search still processing")
    
    # ✅ FIX: Use correct PDF lookup function
    pdf_path = get_pdf_file(search_id)
    
    if not pdf_path or not pdf_path.exists():
        logger.warning(f"⚠️  PDF not found: {search_id}")
        raise HTTPException(
            status_code=404,
            detail="PDF file not available. Check back in a few moments."
        )
    
    logger.info(f"✅ Streaming PDF: {pdf_path}")
    
    return FileResponse(
        path=pdf_path,
        filename=f"{search_id}.pdf",
        media_type="application/pdf"
    )


# ==================== VISUALIZATION JSON ====================

@router.get("/{search_id}/visualization")
async def get_visualization_data(
    search_id: str,
    current_user: dict = Depends(get_current_user)
):
    """
    Get visualization data from stored JSON
    
    ✅ FIXED: Now loads correct *_visualization_*.json file
    """
    
    logger.info(f"📊 Visualization: {search_id}, user={current_user['username']}")
    
    if search_id not in active_searches:
        raise HTTPException(status_code=404, detail="Search not found")
    
    search = active_searches[search_id]
    
    if search.get("user_id") != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    if search.get("status") != "completed":
        raise HTTPException(status_code=202, detail="Search still processing")
    
    # ✅ FIX: Use correct visualization file lookup
    json_path = get_latest_visualization_json(search_id)
    
    if json_path and json_path.exists():
        try:
            logger.info(f"📂 Loading visualization from file: {json_path}")
            with open(json_path, 'r', encoding='utf-8') as f:
                file_data = json.load(f)
            
            logger.info(f"✅ File loaded successfully")
            
            # ✅ Extract profiles from the CORRECT location
            profiles_data = file_data.get("profiles", {})
            summary_data = file_data.get("summary", {})
            
            # Count actual profiles
            strong = profiles_data.get("strong_matches", [])
            possible = profiles_data.get("possible_matches", [])
            weak = profiles_data.get("weak_matches", [])
            needs_review = profiles_data.get("needs_review", [])
            
            logger.info(f"📊 Profiles found in file:")
            logger.info(f"   Strong: {len(strong)}")
            logger.info(f"   Possible: {len(possible)}")
            logger.info(f"   Weak: {len(weak)}")
            logger.info(f"   Needs Review: {len(needs_review)}")
            
            # Build visualization response
            viz_data = {
                "search_id": search_id,
                "timestamp": datetime.now().isoformat(),
                
                # ✅ Use profiles from file
                "profiles": {
                    "strong_matches": strong,
                    "possible_matches": possible,
                    "weak_matches": weak,
                    "needs_review": needs_review
                },
                
                # Statistics
                "statistics": {
                    "total_profiles_found": len(strong) + len(possible) + len(weak) + len(needs_review),
                    "strong_matches": len(strong),
                    "possible_matches": len(possible),
                    "weak_matches": len(weak),
                    "needs_review": len(needs_review),
                    "execution_time": file_data.get("metadata", {}).get("generated_at")
                },
                
                # Confidence
                "confidence": {
                    "overall": summary_data.get("confidence", 0),
                },
                
                # Platform distribution
                "platform_distribution": _calculate_platform_distribution_from_profiles(
                    strong + possible + weak + needs_review
                ),
                
                # Network
                "network": _build_network_graph_from_profiles(
                    strong + possible + weak + needs_review
                ),
                
                # Summary & findings
                "summary": summary_data.get("executive", ""),
                "key_findings": [claim.get("claim") for claim in summary_data.get("key_claims", [])],
            }
            
            logger.info(f"✅ Visualization prepared: {len(strong) + len(possible)} profiles")
            return viz_data
        
        except json.JSONDecodeError as e:
            logger.error(f"❌ JSON decode error: {e}")
        except Exception as e:
            logger.error(f"❌ Error loading from file: {e}", exc_info=True)
    
    logger.warning(f"⚠️  No visualization file found for {search_id}")
    raise HTTPException(
        status_code=404,
        detail="Visualization data not found. Search may still be processing."
    )


# ✅ Helper to extract platform distribution from profiles
def _calculate_platform_distribution_from_profiles(profiles: list) -> dict:
    """Calculate platform distribution from profile list"""
    
    platform_counts = {}
    confidence_by_platform = {}
    
    for profile in profiles:
        platform = profile.get("platform", "Unknown")
        confidence = profile.get("confidence", 0)
        
        if platform not in platform_counts:
            platform_counts[platform] = 0
            confidence_by_platform[platform] = []
        
        platform_counts[platform] += 1
        confidence_by_platform[platform].append(confidence)
    
    avg_confidence = {
        p: sum(cs) / len(cs) for p, cs in confidence_by_platform.items()
    }
    
    return {
        "platforms": platform_counts,
        "average_confidence": avg_confidence,
        "total_profiles": len(profiles),
        "unique_platforms": len(platform_counts)
    }


# ✅ Helper to build network from profiles
def _build_network_graph_from_profiles(profiles: list) -> dict:
    """Build network graph from profile list"""
    
    nodes = []
    edges = []
    
    for profile in profiles:
        node_id = f"{profile.get('platform')}_{profile.get('username')}"
        confidence = profile.get("confidence", 0)
        
        color = "#22c55e" if confidence > 0.9 else "#eab308" if confidence > 0.6 else "#ef4444"
        
        nodes.append({
            "id": node_id,
            "label": f"{profile.get('platform')} - {profile.get('username')}",
            "platform": profile.get("platform"),
            "url": profile.get("url"),
            "confidence": confidence,
            "color": color,
            "size": max(10, confidence * 30)
        })
    
    # Add edges for duplicate accounts
    for i, p1 in enumerate(profiles):
        for j, p2 in enumerate(profiles[i+1:], i+1):
            if p1.get("username") == p2.get("username"):
                node1 = f"{p1.get('platform')}_{p1.get('username')}"
                node2 = f"{p2.get('platform')}_{p2.get('username')}"
                
                edges.append({
                    "source": node1,
                    "target": node2,
                    "weight": 1.0,
                    "type": "same_user"
                })
    
    return {
        "nodes": nodes,
        "edges": edges,
        "layout": "force-directed"
    }


# ==================== BATCH ZIP DOWNLOAD ====================

@router.get("/batch/{batch_id}")
async def download_batch_zip(
    batch_id: str,
    current_user: dict = Depends(get_current_user)
):
    """Download entire batch as ZIP"""
    
    logger.info(f"📦 Batch ZIP: {batch_id}, user={current_user['username']}")
    
    batch_searches = [
        s for s in active_searches.values()
        if s.get("batch_id") == batch_id
    ]
    
    if not batch_searches:
        raise HTTPException(status_code=404, detail="Batch not found")
    
    if batch_searches[0].get("user_id") != current_user["user_id"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    all_completed = all(s.get("status") == "completed" for s in batch_searches)
    if not all_completed:
        completed = sum(1 for s in batch_searches if s.get("status") == "completed")
        raise HTTPException(
            status_code=202,
            detail=f"Batch still processing: {completed}/{len(batch_searches)}"
        )
    
    zip_buffer = io.BytesIO()
    
    try:
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zf:
            metadata = {
                "batch_id": batch_id,
                "total_searches": len(batch_searches),
                "usernames": [s.get("username") for s in batch_searches],
                "created_at": batch_searches[0].get("created_at", datetime.now()).isoformat(),
                "downloaded_at": datetime.now().isoformat()
            }
            zf.writestr("batch_metadata.json", json.dumps(metadata, indent=2))
            
            for search in batch_searches:
                username = search.get("username", "unknown")
                result = search.get("result", {})
                
                # PDF
                pdf_path = result.get("pdf_report_path")
                if pdf_path and Path(pdf_path).exists():
                    zf.write(pdf_path, arcname=f"{username}/report.pdf")
                
                # Visualization JSON
                refined = result.get("refined_profile", {})
                viz = {
                    "profiles": {
                        "strong": refined.get("strong_matches", []),
                        "possible": refined.get("possible_matches", []),
                        "needs_review": refined.get("needs_review", [])
                    },
                    "statistics": result.get("statistics", {}),
                    "confidence": refined.get("adjusted_confidence", 0)
                }
                zf.writestr(f"{username}/visualization.json", json.dumps(viz, indent=2))
        
        zip_buffer.seek(0)
        logger.info(f"✅ Batch ZIP created: {len(zip_buffer.getvalue())} bytes")
        
        return StreamingResponse(
            iter([zip_buffer.getvalue()]),
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="batch_{batch_id}.zip"'}
        )
    
    except Exception as e:
        logger.error(f"❌ ZIP creation failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to create batch download")