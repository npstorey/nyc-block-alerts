"""Email service using SendGrid."""
import logging
from typing import List, Dict, Any
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content
from backend.config import settings

logger = logging.getLogger(__name__)


class EmailService:
    """Service for sending emails via SendGrid."""

    def __init__(self):
        self.api_key = settings.sendgrid_api_key
        self.from_email = settings.from_email
        self.from_name = settings.from_name
        self.base_url = settings.base_url

    def send_email(self, to_email: str, subject: str, html_content: str, text_content: str = None) -> bool:
        """
        Send an email via SendGrid.

        Args:
            to_email: Recipient email address
            subject: Email subject
            html_content: HTML email body
            text_content: Plain text email body (optional)

        Returns:
            True if sent successfully, False otherwise
        """
        if not self.api_key:
            logger.warning("SendGrid API key not configured")
            logger.info(f"[MOCK EMAIL] To: {to_email}, Subject: {subject}")
            return False

        try:
            message = Mail(
                from_email=Email(self.from_email, self.from_name),
                to_emails=To(to_email),
                subject=subject,
                html_content=Content("text/html", html_content)
            )

            if text_content:
                message.add_content(Content("text/plain", text_content))

            sg = SendGridAPIClient(self.api_key)
            response = sg.send(message)

            if response.status_code in [200, 201, 202]:
                logger.info(f"Email sent successfully to {to_email}")
                return True
            else:
                logger.error(f"SendGrid error: {response.status_code} - {response.body}")
                return False

        except Exception as e:
            logger.error(f"Error sending email to {to_email}: {e}")
            return False

    def send_verification_email(self, to_email: str, verification_token: str) -> bool:
        """
        Send email verification message.

        Args:
            to_email: User's email address
            verification_token: Verification token

        Returns:
            True if sent successfully
        """
        verify_url = f"{self.base_url}/verify?token={verification_token}"

        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .button {{
                    display: inline-block;
                    padding: 12px 24px;
                    background-color: #007bff;
                    color: white;
                    text-decoration: none;
                    border-radius: 5px;
                    margin: 20px 0;
                }}
                .footer {{ margin-top: 30px; font-size: 12px; color: #666; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Welcome to NYC Block Alerts!</h1>
                <p>Thank you for subscribing to block notifications. You're one step away from staying informed about everything happening on your block.</p>
                <p>Click the button below to verify your email address:</p>
                <a href="{verify_url}" class="button">Verify Email Address</a>
                <p>Or copy and paste this link into your browser:</p>
                <p><a href="{verify_url}">{verify_url}</a></p>
                <div class="footer">
                    <p>If you didn't sign up for NYC Block Alerts, you can safely ignore this email.</p>
                </div>
            </div>
        </body>
        </html>
        """

        text_content = f"""
        Welcome to NYC Block Alerts!

        Thank you for subscribing to block notifications. You're one step away from staying informed about everything happening on your block.

        Please verify your email address by clicking this link:
        {verify_url}

        If you didn't sign up for NYC Block Alerts, you can safely ignore this email.
        """

        return self.send_email(
            to_email=to_email,
            subject="Verify your NYC Block Alerts subscription",
            html_content=html_content,
            text_content=text_content
        )

    def send_digest_email(
        self,
        to_email: str,
        address: str,
        activities: Dict[str, List[Dict[str, Any]]],
        manage_token: str
    ) -> bool:
        """
        Send daily digest email with block activities.

        Args:
            to_email: User's email address
            address: User's subscribed address
            activities: Dict of activities grouped by type ('construction', 'film', 'event')
            manage_token: Token for managing subscription

        Returns:
            True if sent successfully
        """
        manage_url = f"{self.base_url}/manage?token={manage_token}"

        # Build activity sections
        activity_html = ""
        has_activities = False

        # Construction section
        if activities.get("construction"):
            has_activities = True
            activity_html += "<h2>🚧 Construction & Street Work</h2>"
            for activity in activities["construction"]:
                activity_html += self._format_activity_html(activity)

        # Film permits section
        if activities.get("film"):
            has_activities = True
            activity_html += "<h2>🎬 Film Shoots & Production</h2>"
            for activity in activities["film"]:
                activity_html += self._format_activity_html(activity)

        # Events section
        if activities.get("event"):
            has_activities = True
            activity_html += "<h2>🎉 Events & Street Closures</h2>"
            for activity in activities["event"]:
                activity_html += self._format_activity_html(activity)

        if not has_activities:
            activity_html = "<p>No new activities on your block this week. We'll let you know when something comes up!</p>"

        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
                .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
                .activity {{
                    background-color: #f8f9fa;
                    padding: 15px;
                    margin: 10px 0;
                    border-left: 4px solid #007bff;
                    border-radius: 4px;
                }}
                .activity-date {{ font-weight: bold; color: #007bff; }}
                .activity-title {{ font-size: 16px; font-weight: bold; margin: 5px 0; }}
                .activity-details {{ font-size: 14px; color: #666; }}
                .footer {{
                    margin-top: 30px;
                    padding-top: 20px;
                    border-top: 1px solid #ddd;
                    font-size: 12px;
                    color: #666;
                }}
                h2 {{ color: #333; border-bottom: 2px solid #ddd; padding-bottom: 10px; }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>Your Block Digest</h1>
                <p>Here's what's happening on your block: <strong>{address}</strong></p>
                {activity_html}
                <div class="footer">
                    <p>
                        <a href="{manage_url}">Update preferences</a> |
                        <a href="{self.base_url}/unsubscribe?token={manage_token}">Unsubscribe</a>
                    </p>
                    <p>Powered by NYC Open Data. Built for New Yorkers who want to stay informed.</p>
                </div>
            </div>
        </body>
        </html>
        """

        return self.send_email(
            to_email=to_email,
            subject=f"Your Block Digest for {address.split(',')[0]}",
            html_content=html_content
        )

    def _format_activity_html(self, activity: Dict[str, Any]) -> str:
        """Format a single activity as HTML."""
        # Format dates
        start_date = activity.get("start_date", "")
        end_date = activity.get("end_date", "")
        date_str = self._format_date_range(start_date, end_date)

        # Build activity HTML
        html = f"""
        <div class="activity">
            <div class="activity-date">{date_str}</div>
            <div class="activity-title">{activity.get('title', 'Untitled Activity')}</div>
            <div class="activity-details">
                {activity.get('description', '')}
            </div>
            {f"<div class='activity-details'>Location: {activity.get('location_details', '')}</div>" if activity.get('location_details') else ''}
            {f"<div class='activity-details'>Permit: {activity.get('external_id', '')}</div>" if activity.get('external_id') else ''}
        </div>
        """
        return html

    def _format_date_range(self, start_date: str, end_date: str) -> str:
        """Format date range for display."""
        from datetime import datetime

        try:
            if start_date and end_date:
                start = datetime.fromisoformat(str(start_date).replace('Z', '+00:00'))
                end = datetime.fromisoformat(str(end_date).replace('Z', '+00:00'))

                if start.date() == end.date():
                    return start.strftime("%b %d, %Y")
                else:
                    return f"{start.strftime('%b %d')} - {end.strftime('%b %d, %Y')}"
            elif start_date:
                start = datetime.fromisoformat(str(start_date).replace('Z', '+00:00'))
                return start.strftime("%b %d, %Y")
            else:
                return "Date TBD"
        except Exception:
            return "Date TBD"


# Singleton instance
email_service = EmailService()
