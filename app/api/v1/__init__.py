"""
API v1 routes
"""

from fastapi import APIRouter

from app.api.v1.suspensions import router as suspensions_router
from app.api.v1.cities import router as cities_router
from app.api.v1.sources import router as sources_router

router = APIRouter(prefix="/api/v1")

# Include sub-routers
router.include_router(suspensions_router, prefix="/suspensions", tags=["Suspensions"])
router.include_router(cities_router, prefix="/cities", tags=["Cities"])
router.include_router(sources_router, prefix="/sources", tags=["Sources"])
