"""API module initialization"""
from fastapi import APIRouter

def create_app():
    """Create and configure FastAPI app"""
    from fastapi import FastAPI
    from api.routes import search, status, reports
    
    app = FastAPI(
        title="RAVEN OSINT Engine",
        description="Open Source Intelligence (OSINT) Investigation Platform",
        version="2.0.0"
    )
    
    # Include routers
    app.include_router(search.router, prefix="/api/v1", tags=["search"])
    app.include_router(status.router, prefix="/api/v1", tags=["status"])
    app.include_router(reports.router, prefix="/api/v1", tags=["reports"])
    
    return app