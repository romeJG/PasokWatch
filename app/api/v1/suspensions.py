"""
Suspension announcement API endpoints
"""

from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from typing import Optional, List
from datetime import date, datetime

from app.database import get_db
from app.models.suspension import SuspensionAnnouncement
from app.models.raw_source import RawSource
from app.schemas.suspension import (
    SuspensionResponse,
    SuspensionDetailResponse,
    SuspensionListResponse,
    MetaInfo,
    VerificationStatus,
)

router = APIRouter()


@router.get("", response_model=SuspensionListResponse)
async def list_suspensions(
    city: Optional[str] = Query(None, description="Filter by city"),
    date: Optional[date] = Query(None, description="Filter by effective date"),
    type: Optional[str] = Query(None, description="Filter by suspension type (classes/work/both)"),
    status: Optional[VerificationStatus] = Query(None, description="Filter by verification status"),
    limit: int = Query(50, ge=1, le=100, description="Maximum results"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    db: AsyncSession = Depends(get_db),
):
    """
    List suspension announcements.
    
    Supports filtering by city, date, type, and verification status.
    """
    # Build query
    query = select(SuspensionAnnouncement).order_by(
        SuspensionAnnouncement.effective_date.desc(),
        SuspensionAnnouncement.created_at.desc(),
    )
    
    # Apply filters
    filters = []
    if city:
        filters.append(SuspensionAnnouncement.city.ilike(f"%{city}%"))
    if date:
        filters.append(SuspensionAnnouncement.effective_date == date)
    if type:
        filters.append(SuspensionAnnouncement.suspension_type == type)
    if status:
        filters.append(SuspensionAnnouncement.verification_status == status.value)
    
    if filters:
        query = query.where(and_(*filters))
    
    # Apply pagination
    query = query.offset(offset).limit(limit)
    
    # Execute query
    result = await db.execute(query)
    suspensions = result.scalars().all()
    
    # Get total count
    count_query = select(func.count(SuspensionAnnouncement.id))
    if filters:
        count_query = count_query.where(and_(*filters))
    count_result = await db.execute(count_query)
    total = count_result.scalar() or 0
    
    # Calculate data freshness
    last_updated = datetime.now()
    freshness_minutes = 0  # Would calculate from last scrape time
    
    return SuspensionListResponse(
        data=[SuspensionResponse.model_validate(s) for s in suspensions],
        meta=MetaInfo(
            total=total,
            last_updated=last_updated,
            data_freshness_minutes=freshness_minutes,
        ),
    )


@router.get("/active", response_model=SuspensionListResponse)
async def get_active_suspensions(
    ncr_only: bool = Query(True, description="Limit to NCR cities"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get currently active suspension announcements.
    
    Active means:
    - Effective date is today or in the future
    - Verification status is 'verified' or 'pending'
    """
    today = date.today()
    
    query = select(SuspensionAnnouncement).where(
        SuspensionAnnouncement.effective_date >= today,
        SuspensionAnnouncement.verification_status.in_(['verified', 'pending']),
    ).order_by(
        SuspensionAnnouncement.effective_date,
        SuspensionAnnouncement.created_at,
    )
    
    if ncr_only:
        from app.config import settings
        query = query.where(SuspensionAnnouncement.city.in_(settings.NCR_CITIES))
    
    result = await db.execute(query)
    suspensions = result.scalars().all()
    
    return SuspensionListResponse(
        data=[SuspensionResponse.model_validate(s) for s in suspensions],
        meta=MetaInfo(
            total=len(suspensions),
            last_updated=datetime.now(),
            data_freshness_minutes=0,
        ),
    )


@router.get("/{suspension_id}", response_model=SuspensionDetailResponse)
async def get_suspension(
    suspension_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Get detailed information about a specific suspension announcement.
    
    Includes source information and corroborating announcements.
    """
    # Fetch suspension with raw source
    query = select(SuspensionAnnouncement).where(
        SuspensionAnnouncement.id == suspension_id
    )
    
    result = await db.execute(query)
    suspension = result.scalars().first()
    
    if not suspension:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Suspension announcement {suspension_id} not found",
        )
    
    # Count corroborating announcements
    coro_query = select(func.count(SuspensionAnnouncement.id)).where(
        SuspensionAnnouncement.city == suspension.city,
        SuspensionAnnouncement.effective_date == suspension.effective_date,
        SuspensionAnnouncement.suspension_type == suspension.suspension_type,
        SuspensionAnnouncement.id != suspension.id,
        SuspensionAnnouncement.verification_status.in_(['verified', 'pending']),
    )
    
    coro_result = await db.execute(coro_query)
    corroborating_count = coro_result.scalar() or 0
    
    # Build response
    response_dict = suspension.to_detail_dict()
    response_dict['corroborating_count'] = corroborating_count
    
    return response_dict


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_suspension(
    # Would add request body schema here
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new suspension announcement.
    
    Typically called by the NLP pipeline after processing scraped content.
    """
    # Implementation would go here
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Manual creation not yet implemented",
    )


@router.patch("/{suspension_id}")
async def update_suspension(
    suspension_id: str,
    # Would add request body schema here
    db: AsyncSession = Depends(get_db),
):
    """
    Update a suspension announcement.
    
    Used for manual verification or status updates.
    """
    # Check if exists
    query = select(SuspensionAnnouncement).where(
        SuspensionAnnouncement.id == suspension_id
    )
    
    result = await db.execute(query)
    suspension = result.scalars().first()
    
    if not suspension:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Suspension announcement {suspension_id} not found",
        )
    
    # Implementation would go here
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Update not yet implemented",
    )


@router.delete("/{suspension_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_suspension(
    suspension_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a suspension announcement.
    
    Only allowed for flagged or retracted announcements.
    """
    # Check if exists
    query = select(SuspensionAnnouncement).where(
        SuspensionAnnouncement.id == suspension_id
    )
    
    result = await db.execute(query)
    suspension = result.scalars().first()
    
    if not suspension:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Suspension announcement {suspension_id} not found",
        )
    
    # Only allow deletion of flagged/retracted
    if suspension.verification_status not in ['flagged', 'retracted']:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only flagged or retracted announcements can be deleted",
        )
    
    # Delete
    await db.delete(suspension)
    await db.commit()
    
    return None
