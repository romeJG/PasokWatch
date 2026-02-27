"""
Cities API endpoints
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from datetime import date, datetime

from app.database import get_db
from app.models.suspension import SuspensionAnnouncement
from app.schemas.city import CityResponse, CityListResponse, CityStatus
from app.config import settings

router = APIRouter()


@router.get("", response_model=CityListResponse)
async def list_cities(
    db: AsyncSession = Depends(get_db),
):
    """
    List all monitored NCR cities with their current status.
    """
    today = date.today()
    cities = []
    with_active = 0
    
    for city_name in settings.NCR_CITIES:
        # Query for active suspensions in this city
        query = select(
            func.count(SuspensionAnnouncement.id),
            func.max(SuspensionAnnouncement.created_at),
        ).where(
            SuspensionAnnouncement.city == city_name,
            SuspensionAnnouncement.effective_date >= today,
            SuspensionAnnouncement.verification_status.in_(['verified', 'pending']),
        )
        
        result = await db.execute(query)
        row = result.first()
        
        active_count = row[0] or 0
        last_announcement = row[1]
        
        has_active = active_count > 0
        if has_active:
            with_active += 1
        
        cities.append(CityResponse(
            name=city_name,
            region="NCR",
            is_monitored=True,
            status=CityStatus(
                name=city_name,
                has_active_suspensions=has_active,
                active_count=active_count,
                last_announcement_at=last_announcement,
            ),
        ))
    
    return CityListResponse(
        cities=cities,
        total=len(cities),
        with_active_suspensions=with_active,
    )


@router.get("/{city_name}", response_model=CityResponse)
async def get_city(
    city_name: str,
    db: AsyncSession = Depends(get_db),
):
    """
    Get detailed information about a specific city.
    """
    today = date.today()
    
    # Normalize city name
    normalized_city = city_name.replace("-", " ").title()
    if normalized_city not in settings.NCR_CITIES:
        # Try exact match
        normalized_city = city_name
    
    # Query for active suspensions
    query = select(
        func.count(SuspensionAnnouncement.id),
        func.max(SuspensionAnnouncement.created_at),
    ).where(
        SuspensionAnnouncement.city.ilike(f"%{normalized_city}%"),
        SuspensionAnnouncement.effective_date >= today,
        SuspensionAnnouncement.verification_status.in_(['verified', 'pending']),
    )
    
    result = await db.execute(query)
    row = result.first()
    
    active_count = row[0] or 0
    last_announcement = row[1]
    
    return CityResponse(
        name=normalized_city,
        region="NCR",
        is_monitored=normalized_city in settings.NCR_CITIES,
        status=CityStatus(
            name=normalized_city,
            has_active_suspensions=active_count > 0,
            active_count=active_count,
            last_announcement_at=last_announcement,
        ),
    )
