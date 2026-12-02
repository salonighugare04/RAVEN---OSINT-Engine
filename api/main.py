"""
RAVEN OSINT API
FastAPI backend for RAVEN orchestrator
"""
import sys
import os
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging
from datetime import datetime

from api.routes import search, reports, status, auth, downloads

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    logger.info("🚀 RAVEN API starting...")
    yield
    logger.info("🔌 RAVEN API shutting down...")


app = FastAPI(
    title="RAVEN OSINT API",
    description="Reconnaissance and Verification Engine for Network Intelligence",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://localhost:5173",
        "http://localhost:8080",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==================== INCLUDE ROUTERS ====================

# Auth (no prefix - standalone)
app.include_router(auth.router)

# API v1 routes (with /api/v1 prefix)
app.include_router(search.router, prefix="/api/v1")
app.include_router(downloads.router, prefix="/api/v1")
app.include_router(reports.router, prefix="/api/v1")
app.include_router(status.router, prefix="/api/v1")


# ==================== ROOT ENDPOINTS ====================

@app.get("/")
async def root():
    """API root - health check"""
    return {
        "service": "RAVEN OSINT API",
        "version": "2.0.0",
        "status": "operational",
        "timestamp": datetime.now().isoformat(),
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Handle uncaught exceptions"""
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc),
            "timestamp": datetime.now().isoformat()
        }
    )


if __name__ == "__main__": 
    import uvicorn
    logger.info("🚀 Starting RAVEN API server...")
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )