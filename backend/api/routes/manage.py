"""User management route handler."""
import logging
from fastapi import APIRouter, Query, Depends, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from backend.db.database import get_db
from backend.models.user import User
from backend.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()
templates = Jinja2Templates(directory="frontend/templates")


@router.get("/manage", response_class=HTMLResponse)
async def manage_subscription(
    request: Request,
    token: str = Query(...),
    db: Session = Depends(get_db)
):
    """
    Show subscription management page.

    Args:
        token: Manage token from email link

    Returns:
        Management page with user info
    """
    # Find user by manage token
    user = db.query(User).filter(User.manage_token == token).first()

    if not user:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "message": "Invalid link. Please check the link from your email.",
                "base_url": settings.base_url
            }
        )

    return templates.TemplateResponse(
        "manage.html",
        {
            "request": request,
            "user": user,
            "base_url": settings.base_url,
            "feed_url": f"{settings.base_url}/feed/{user.manage_token}.ics"
        }
    )


@router.post("/manage/update", response_class=HTMLResponse)
async def update_subscription(
    request: Request,
    token: str = Form(...),
    email: str = Form(None),
    db: Session = Depends(get_db)
):
    """
    Update user subscription details.

    Args:
        token: Manage token
        email: New email address (optional)

    Returns:
        Updated management page
    """
    user = db.query(User).filter(User.manage_token == token).first()

    if not user:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "message": "Invalid link.",
                "base_url": settings.base_url
            }
        )

    # Update email if provided
    if email and email != user.email:
        # Check if email is already in use
        existing = db.query(User).filter(User.email == email).first()
        if existing and existing.id != user.id:
            return templates.TemplateResponse(
                "manage.html",
                {
                    "request": request,
                    "user": user,
                    "error": "This email is already in use.",
                    "base_url": settings.base_url,
                    "feed_url": f"{settings.base_url}/feed/{user.manage_token}.ics"
                }
            )

        user.email = email
        db.commit()
        logger.info(f"User {user.id} updated email to {email}")

    return templates.TemplateResponse(
        "manage.html",
        {
            "request": request,
            "user": user,
            "success": "Subscription updated successfully!",
            "base_url": settings.base_url,
            "feed_url": f"{settings.base_url}/feed/{user.manage_token}.ics"
        }
    )


@router.get("/unsubscribe", response_class=HTMLResponse)
async def unsubscribe(
    request: Request,
    token: str = Query(...),
    db: Session = Depends(get_db)
):
    """
    Unsubscribe user from notifications.

    Args:
        token: Manage token from email link

    Returns:
        Unsubscribe confirmation page
    """
    user = db.query(User).filter(User.manage_token == token).first()

    if not user:
        return templates.TemplateResponse(
            "error.html",
            {
                "request": request,
                "message": "Invalid link.",
                "base_url": settings.base_url
            }
        )

    # Deactivate user
    user.active = False
    db.commit()

    logger.info(f"User unsubscribed: {user.id} - {user.email}")

    return templates.TemplateResponse(
        "unsubscribe_result.html",
        {
            "request": request,
            "user_email": user.email,
            "base_url": settings.base_url
        }
    )


@router.post("/resubscribe", response_class=HTMLResponse)
async def resubscribe(
    request: Request,
    token: str = Form(...),
    db: Session = Depends(get_db)
):
    """
    Reactivate a subscription.

    Args:
        token: Manage token

    Returns:
        Redirect to management page
    """
    user = db.query(User).filter(User.manage_token == token).first()

    if user:
        user.active = True
        db.commit()
        logger.info(f"User resubscribed: {user.id} - {user.email}")

    return RedirectResponse(url=f"/manage?token={token}", status_code=303)
