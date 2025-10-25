"""Email verification route handler."""
import logging
from fastapi import APIRouter, Query, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from backend.db.database import get_db
from backend.models.user import User
from backend.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()
templates = Jinja2Templates(directory="frontend/templates")


@router.get("/verify", response_class=HTMLResponse)
async def verify_email(
    request: Request,
    token: str = Query(...),
    db: Session = Depends(get_db)
):
    """
    Verify user's email address.

    Args:
        token: Verification token from email link

    Returns:
        Success page or error page
    """
    # Find user by verification token
    user = db.query(User).filter(User.verification_token == token).first()

    if not user:
        return templates.TemplateResponse(
            "verify_result.html",
            {
                "request": request,
                "success": False,
                "message": "Invalid verification link. Please try subscribing again.",
                "base_url": settings.base_url
            }
        )

    if user.verified:
        return templates.TemplateResponse(
            "verify_result.html",
            {
                "request": request,
                "success": True,
                "message": "Your email is already verified! You're all set.",
                "user_address": user.address,
                "manage_url": f"{settings.base_url}/manage?token={user.manage_token}",
                "base_url": settings.base_url
            }
        )

    # Verify user
    user.verified = True
    db.commit()

    logger.info(f"User verified: {user.id} - {user.email}")

    return templates.TemplateResponse(
        "verify_result.html",
        {
            "request": request,
            "success": True,
            "message": "Email verified successfully! You'll start receiving daily digests.",
            "user_address": user.address,
            "manage_url": f"{settings.base_url}/manage?token={user.manage_token}",
            "base_url": settings.base_url
        }
    )
