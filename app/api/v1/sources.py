"""
Sources API endpoints
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.database import get_db
from app.models.source import MonitoredSource
from app.schemas.source import SourceResponse, SourceListResponse

router = APIRouter()


@router.get("", response_model=SourceListResponse)
async def list_sources(
    db: AsyncSession = Depends(get_db),
):
    """
    List all monitored data sources with their status.
    """
    query = select(MonitoredSource).order_by(
        MonitoredSource.tier,
        MonitoredSource.name,
    )
    
    result = await db.execute(query)
    sources = result.scalars().all()
    
    # Group by tier
    by_tier = {}
    for source in sources:
        tier_key = f"tier_{source.tier}"
        if tier_key not in by_tier:
            by_tier[tier_key] = 0
        by_tier[tier_key] += 1
    
    return SourceListResponse(
        sources=[SourceResponse.model_validate(s) for s in sources],
        total=len(sources),
        by_tier=by_tier,
    )


@router.get("/{source_id}", response_model=SourceResponse)
async def get_source(
    source_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Get detailed information about a specific data source.
    """
    query = select(MonitoredSource).where(
        MonitoredSource.id == source_id
    )
    
    result = await db.execute(query)
    source = result.scalars().first()
    
    if not source:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=404,
            detail=f"Source {source_id} not found",
        )
    
    return SourceResponse.model_validate(source)
