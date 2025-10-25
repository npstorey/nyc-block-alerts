"""Subscribe route handler."""
import logging
import secrets
from fastapi import APIRouter, Form, Depends, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from backend.db.database import get_db
from backend.models.user import User
from backend.services.geocoding import geocoding_service
from backend.services.email import email_service
from backend.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()
templates = Jinja2Templates(directory="frontend/templates")


@router.post("/subscribe", response_class=HTMLResponse)
async def subscribe(
    request: Request,
    email: str = Form(...),
    address: str = Form(...),
    db: Session = Depends(get_db)
):
    """
    Handle subscription form submission.

    Steps:
    1. Validate email and address
    2. Geocode address to get coordinates and block ID
    3. Create user record with verification token
    4. Send verification email
    5. Show confirmation page
    """
    # Check if user already exists
    existing_user = db.query(User).filter(User.email == email).first()

    if existing_user:
        if existing_user.verified:
            return templates.TemplateResponse(
                "subscribe_result.html",
                {
                    "request": request,
                    "success": False,
                    "message": "This email is already subscribed. Check your inbox for the manage link.",
                    "base_url": settings.base_url
                }
            )
        else:
            # Resend verification email
            email_service.send_verification_email(
                to_email=existing_user.email,
                verification_token=existing_user.verification_token
            )
            return templates.TemplateResponse(
                "subscribe_result.html",
                {
                    "request": request,
                    "success": True,
                    "message": "Verification email resent! Please check your inbox.",
                    "base_url": settings.base_url
                }
            )

    # Geocode address
    logger.info(f"Geocoding address: {address}")
    geocode_result = await geocoding_service.geocode_address(address)

    if not geocode_result.is_valid():
        error_msg = geocode_result.error or "Could not find this address. Please check and try again."
        return templates.TemplateResponse(
            "subscribe_result.html",
            {
                "request": request,
                "success": False,
                "message": f"Address validation failed: {error_msg}",
                "base_url": settings.base_url
            }
        )

    # Generate tokens
    verification_token = secrets.token_urlsafe(32)
    manage_token = secrets.token_urlsafe(32)

    # Create user
    user = User(
        email=email,
        address=address,
        normalized_address=geocode_result.normalized_address,
        latitude=geocode_result.latitude,
        longitude=geocode_result.longitude,
        block_id=geocode_result.block_id,
        bbl=geocode_result.bbl,
        verified=False,
        verification_token=verification_token,
        manage_token=manage_token,
        active=True
    )

    db.add(user)
    db.commit()

    logger.info(f"User created: {user.id} - {user.email} - Block: {user.block_id}")

    # Send verification email
    email_sent = email_service.send_verification_email(
        to_email=user.email,
        verification_token=verification_token
    )

    if email_sent:
        message = "Success! Please check your email to verify your subscription."
    else:
        message = "Subscription created, but we couldn't send the verification email. Please contact support."

    return templates.TemplateResponse(
        "subscribe_result.html",
        {
            "request": request,
            "success": email_sent,
            "message": message,
            "base_url": settings.base_url
        }
    )
