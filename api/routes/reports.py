"""
Reports Routes
GET /api/v1/reports - List all reports
GET /api/v1/reports/{report_id} - Get specific report
"""
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from fastapi import APIRouter, HTTPException, Query, Depends
from fastapi.responses import FileResponse
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional
import json
import re

from orchestrator.config import get_config
from api.routes.auth import get_current_user
from api.models import ReportListItem, ReportListResponse, ReportDetailResponse

router = APIRouter(prefix="/reports", tags=["Reports"])  # ✅ FIX: Add prefix
logger = logging.getLogger(__name__)


def get_output_dir() -> Path:
    """Get output directory from config"""
    config = get_config()
    return Path(config.output.output_dir)


def parse_report_metadata(report_file: Path) -> Optional[ReportListItem]:
    """Parse report file and extract metadata"""
    try:
        report_id = report_file.stem
        parts = report_id.split("_")
        
        if len(parts) >= 3:
            search_username = parts[0]
            date_str = parts[1]
            time_str = parts[2]
            
            try:
                created_at = datetime.strptime(
                    f"{date_str}_{time_str}",
                    "%Y%m%d_%H%M%S"
                )
            except:
                created_at = datetime.fromtimestamp(report_file.stat().st_mtime)
        else:
            search_username = report_id
            created_at = datetime.fromtimestamp(report_file.stat().st_mtime)
        
        platform_count = 0
        confidence = 0.0
        search_email = None
        
        with open(report_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
            platform_match = re.search(r'Final profiles shown:\s*(\d+)', content)
            if platform_match:
                platform_count = int(platform_match.group(1))
            
            confidence_match = re.search(r'adjusted_confidence["\']?\s*[:\]]*\s*([\d.]+)', content, re.IGNORECASE)
            if confidence_match:
                try:
                    confidence = float(confidence_match.group(1))
                except:
                    confidence = 0.0
            
            email_match = re.search(r'email["\']?\s*[:\]]*\s*([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})', content)
            if email_match:
                search_email = email_match.group(1)
        
        return ReportListItem(
            report_id=report_id,
            search_username=search_username,
            search_email=search_email,
            created_at=created_at,
            platform_count=platform_count,
            confidence=confidence,
            status="completed"
        )
    
    except Exception as e:
        logger.warning(f"Failed to parse report {report_file}: {e}")
        return None


@router.get("")  # ✅ FIX: Remove "/reports" (now handled by prefix)
async def list_reports(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    sort_by: str = Query("date_desc")
):
    """List all reports with pagination"""
    
    logger.info(f"📋 Listing reports: page={page}, limit={limit}")
    
    output_dir = get_output_dir()
    
    if not output_dir.exists():
        return ReportListResponse(
            reports=[],
            pagination={
                "current_page": page,
                "total_pages": 0,
                "total_reports": 0,
                "per_page": limit
            }
        )
    
    report_files = sorted(
        output_dir.glob("*.txt"),
        key=lambda x: x.stat().st_mtime,
        reverse=True
    )
    
    reports = []
    for report_file in report_files:
        report_item = parse_report_metadata(report_file)
        if report_item:
            reports.append(report_item)
    
    if sort_by == "date_asc":
        reports.sort(key=lambda x: x.created_at)
    elif sort_by == "confidence_desc":
        reports.sort(key=lambda x: x.confidence, reverse=True)
    else:
        reports.sort(key=lambda x: x.created_at, reverse=True)
    
    total_reports = len(reports)
    total_pages = (total_reports + limit - 1) // limit if total_reports > 0 else 1
    start_idx = (page - 1) * limit
    end_idx = start_idx + limit
    
    paginated_reports = reports[start_idx:end_idx]
    
    return ReportListResponse(
        reports=paginated_reports,
        pagination={
            "current_page": page,
            "total_pages": total_pages,
            "total_reports": total_reports,
            "per_page": limit
        }
    )


@router.get("/{report_id}")  # ✅ FIX: Remove "/reports" prefix
async def get_report(report_id: str):
    """Get specific report"""
    
    logger.info(f"📋 Getting report: {report_id}")
    
    output_dir = get_output_dir()
    
    text_file = output_dir / f"{report_id}.txt"
    json_file = output_dir / f"{report_id}.json"
    pdf_file = output_dir / f"{report_id}.pdf"
    
    if not text_file.exists() and not json_file.exists() and not pdf_file.exists():
        raise HTTPException(status_code=404, detail="Report not found")
    
    content = {}
    
    if text_file.exists():
        with open(text_file, 'r', encoding='utf-8') as f:
            content["text"] = f.read()
    
    if json_file.exists():
        with open(json_file, 'r', encoding='utf-8') as f:
            content["json"] = json.load(f)
    
    if pdf_file.exists():
        content["has_pdf"] = True
    
    if not content:
        raise HTTPException(status_code=404, detail="Report is empty")
    
    return ReportDetailResponse(
        report_id=report_id,
        content=content
    )


@router.get("/{report_id}/download")
async def download_report(
    report_id: str,
    format: str = Query("pdf", regex="^(text|json|pdf)$")
):
    """Download report file"""
    
    logger.info(f"📥 Downloading: {report_id}, format={format}")
    
    output_dir = get_output_dir()
    
    extension_map = {"text": "txt", "json": "json", "pdf": "pdf"}
    media_type_map = {
        "txt": "text/plain",
        "json": "application/json",
        "pdf": "application/pdf"
    }
    
    ext = extension_map[format]
    report_file = output_dir / f"{report_id}.{ext}"
    
    if not report_file.exists():
        raise HTTPException(status_code=404, detail=f"Report not found in {format} format")
    
    return FileResponse(
        path=report_file,
        media_type=media_type_map[ext],
        filename=f"{report_id}.{ext}",
        headers={"Content-Disposition": f'attachment; filename="{report_id}.{ext}"'}
    )