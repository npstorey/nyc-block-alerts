"""Worker for generating and sending daily digest emails."""
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any
from sqlalchemy import and_, or_
from backend.workers.celery_app import app
from backend.db.database import SessionLocal
from backend.models.user import User
from backend.models.activity import BlockActivity
from backend.models.notification import NotificationSent
from backend.services.email import email_service
from backend.config import settings

logger = logging.getLogger(__name__)


@app.task(name="backend.workers.digest_generator.generate_daily_digests")
def generate_daily_digests():
    """
    Generate and send daily digest emails to all active users.

    For each verified user:
    1. Find activities on their block in the next N days OR currently ongoing
    2. Exclude activities already notified about
    3. Generate and send email digest
    4. Log sent notifications
    """
    db = SessionLocal()

    try:
        # Get all verified, active users
        users = db.query(User).filter(
            User.verified == True,
            User.active == True
        ).all()

        logger.info(f"Generating digests for {len(users)} users")

        sent_count = 0
        skipped_count = 0

        for user in users:
            try:
                result = generate_user_digest(db, user)
                if result:
                    sent_count += 1
                else:
                    skipped_count += 1
            except Exception as e:
                logger.error(f"Error generating digest for user {user.id}: {e}")
                continue

        logger.info(f"Digest generation completed: {sent_count} sent, {skipped_count} skipped (no new activities)")

    except Exception as e:
        logger.error(f"Digest generation failed: {e}")
        raise

    finally:
        db.close()


def generate_user_digest(db, user: User) -> bool:
    """
    Generate and send digest for a single user.

    Args:
        db: Database session
        user: User object

    Returns:
        True if digest was sent, False if skipped (no activities)
    """
    # Find activities on user's block
    activities = find_user_activities(db, user)

    if not activities:
        logger.debug(f"No new activities for user {user.id}")
        return False

    # Group activities by source
    grouped_activities = {
        "construction": [],
        "film": [],
        "event": []
    }

    for activity in activities:
        activity_dict = {
            "id": activity.id,
            "title": activity.title,
            "description": activity.description,
            "location_details": activity.location_details,
            "external_id": activity.external_id,
            "start_date": activity.start_date,
            "end_date": activity.end_date,
            "activity_type": activity.activity_type
        }
        grouped_activities[activity.source].append(activity_dict)

    # Send email digest
    success = email_service.send_digest_email(
        to_email=user.email,
        address=user.address,
        activities=grouped_activities,
        manage_token=user.manage_token
    )

    if success:
        # Log notifications
        for activity in activities:
            notification = NotificationSent(
                user_id=user.id,
                activity_id=activity.id,
                notification_type="digest"
            )
            db.add(notification)

        # Update user's last_notified_at
        user.last_notified_at = datetime.now()

        db.commit()

        logger.info(f"Digest sent to user {user.id} ({user.email}) with {len(activities)} activities")
        return True
    else:
        logger.warning(f"Failed to send digest to user {user.id}")
        return False


def find_user_activities(db, user: User) -> List[BlockActivity]:
    """
    Find activities relevant to a user.

    Criteria:
    - Activity is on user's block (matching block_id)
    - Activity starts in the next N days OR is currently ongoing
    - User hasn't been notified about this activity yet

    Args:
        db: Database session
        user: User object

    Returns:
        List of BlockActivity objects
    """
    if not user.block_id:
        logger.warning(f"User {user.id} has no block_id")
        return []

    now = datetime.now()
    future_date = now + timedelta(days=settings.digest_lookahead_days)

    # Query for activities
    activities = db.query(BlockActivity).filter(
        # Match block
        BlockActivity.location_block_id == user.block_id,

        # Activity is upcoming or ongoing
        or_(
            # Upcoming: starts between now and future date
            and_(
                BlockActivity.start_date >= now,
                BlockActivity.start_date <= future_date
            ),
            # Ongoing: started in the past but ends in the future
            and_(
                BlockActivity.start_date <= now,
                BlockActivity.end_date >= now
            )
        ),

        # Not already notified
        ~BlockActivity.id.in_(
            db.query(NotificationSent.activity_id).filter(
                NotificationSent.user_id == user.id
            )
        )
    ).order_by(BlockActivity.start_date.asc()).all()

    return activities


# Manual trigger function for testing
def send_test_digest(user_email: str):
    """
    Send a test digest to a specific user (for testing).

    Args:
        user_email: User's email address
    """
    db = SessionLocal()

    try:
        user = db.query(User).filter(User.email == user_email).first()

        if not user:
            logger.error(f"User not found: {user_email}")
            return False

        if not user.verified:
            logger.error(f"User not verified: {user_email}")
            return False

        result = generate_user_digest(db, user)

        if result:
            logger.info(f"Test digest sent to {user_email}")
        else:
            logger.info(f"No activities to send to {user_email}")

        return result

    finally:
        db.close()
