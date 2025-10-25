"""iCal feed route handler."""
import logging
from datetime import datetime, timedelta
from fastapi import APIRouter, Path, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
from backend.db.database import get_db
from backend.models.user import User
from backend.models.activity import BlockActivity
from backend.services.calendar import calendar_service
from backend.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/feed/{token}.ics")
async def get_ical_feed(
    token: str = Path(...),
    db: Session = Depends(get_db)
):
    """
    Generate iCal feed for user's block activities.

    Args:
        token: User's manage token

    Returns:
        iCal feed file (.ics)
    """
    # Find user by manage token
    user = db.query(User).filter(User.manage_token == token).first()

    if not user:
        return Response(
            content="Invalid feed URL",
            status_code=404,
            media_type="text/plain"
        )

    if not user.block_id:
        return Response(
            content="No block ID for this user",
            status_code=400,
            media_type="text/plain"
        )

    # Get activities for user's block
    # Include past 30 days and future 90 days
    past_date = datetime.now() - timedelta(days=30)
    future_date = datetime.now() + timedelta(days=90)

    activities = db.query(BlockActivity).filter(
        BlockActivity.location_block_id == user.block_id,
        or_(
            and_(
                BlockActivity.start_date >= past_date,
                BlockActivity.start_date <= future_date
            ),
            and_(
                BlockActivity.end_date >= past_date,
                BlockActivity.end_date <= future_date
            )
        )
    ).order_by(BlockActivity.start_date.asc()).all()

    # Convert to dictionaries
    activity_dicts = []
    for activity in activities:
        activity_dicts.append({
            "id": activity.id,
            "source": activity.source,
            "external_id": activity.external_id,
            "activity_type": activity.activity_type,
            "title": activity.title,
            "description": activity.description,
            "location_address": activity.location_address,
            "location_details": activity.location_details,
            "start_date": activity.start_date,
            "end_date": activity.end_date
        })

    # Generate iCal feed
    ical_content = calendar_service.generate_ical_feed(
        user_email=user.email,
        user_address=user.address,
        activities=activity_dicts
    )

    logger.info(f"Generated iCal feed for user {user.id} with {len(activity_dicts)} activities")

    # Return iCal file
    return Response(
        content=ical_content,
        media_type="text/calendar",
        headers={
            "Content-Disposition": f"attachment; filename=nyc-block-alerts-{user.block_id}.ics"
        }
    )
