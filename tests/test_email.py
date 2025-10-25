"""Tests for email service."""
import pytest
from backend.services.email import EmailService


def test_format_date_range():
    """Test date range formatting."""
    service = EmailService()

    # Test same day
    result = service._format_date_range("2025-10-25", "2025-10-25")
    assert "Oct 25" in result

    # Test date range
    result = service._format_date_range("2025-10-25", "2025-10-27")
    assert "Oct 25" in result
    assert "Oct 27" in result


def test_format_activity_html():
    """Test activity HTML formatting."""
    service = EmailService()

    activity = {
        "title": "Test Construction",
        "description": "Test description",
        "location_details": "Main St between 1st and 2nd",
        "external_id": "TEST123",
        "start_date": "2025-10-25",
        "end_date": "2025-10-27"
    }

    html = service._format_activity_html(activity)

    assert "Test Construction" in html
    assert "Test description" in html
    assert "TEST123" in html
