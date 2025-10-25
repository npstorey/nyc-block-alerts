"""iCal calendar feed generation service."""
import logging
from typing import List, Dict, Any
from datetime import datetime
from icalendar import Calendar, Event
from backend.config import settings

logger = logging.getLogger(__name__)


class CalendarService:
    """Service for generating iCal feeds."""

    def __init__(self):
        self.base_url = settings.base_url

    def generate_ical_feed(
        self,
        user_email: str,
        user_address: str,
        activities: List[Dict[str, Any]]
    ) -> str:
        """
        Generate iCal feed for user's block activities.

        Args:
            user_email: User's email address
            user_address: User's subscribed address
            activities: List of activity dictionaries

        Returns:
            iCal format string
        """
        cal = Calendar()

        # Set calendar properties
        cal.add('prodid', '-//NYC Block Alerts//nyc-block-alerts//EN')
        cal.add('version', '2.0')
        cal.add('calscale', 'GREGORIAN')
        cal.add('method', 'PUBLISH')
        cal.add('x-wr-calname', f'NYC Block Alerts - {user_address.split(",")[0]}')
        cal.add('x-wr-caldesc', f'Notifications for activities on your block: {user_address}')
        cal.add('x-wr-timezone', 'America/New_York')

        # Add each activity as an event
        for activity in activities:
            event = self._create_event(activity)
            if event:
                cal.add_component(event)

        return cal.to_ical().decode('utf-8')

    def _create_event(self, activity: Dict[str, Any]) -> Event:
        """
        Create an iCal event from an activity.

        Args:
            activity: Activity dictionary

        Returns:
            iCalendar Event object
        """
        event = Event()

        # Set event summary (title)
        title = activity.get('title') or activity.get('activity_type', 'Block Activity')
        event.add('summary', f"{self._get_emoji(activity['source'])} {title}")

        # Set description
        description_parts = []

        if activity.get('description'):
            description_parts.append(activity['description'])

        if activity.get('location_details'):
            description_parts.append(f"Location: {activity['location_details']}")

        if activity.get('external_id'):
            description_parts.append(f"Permit/Event ID: {activity['external_id']}")

        description_parts.append(f"\nSource: {activity['source'].upper()}")
        description_parts.append(f"Activity Type: {activity.get('activity_type', 'N/A')}")

        event.add('description', '\n\n'.join(description_parts))

        # Set location
        location = activity.get('location_address') or activity.get('location_details', '')
        if location:
            event.add('location', location)

        # Set start and end dates
        if activity.get('start_date'):
            start_date = self._parse_datetime(activity['start_date'])
            if start_date:
                event.add('dtstart', start_date)

        if activity.get('end_date'):
            end_date = self._parse_datetime(activity['end_date'])
            if end_date:
                event.add('dtend', end_date)
        elif activity.get('start_date'):
            # If no end date, use start date
            event.add('dtend', start_date)

        # Set unique ID
        event.add('uid', f"{activity['source']}-{activity.get('external_id', activity['id'])}@nyc-block-alerts")

        # Set creation timestamp
        event.add('dtstamp', datetime.now())

        # Set status
        event.add('status', 'CONFIRMED')

        # Add categories
        event.add('categories', [activity['source'].upper()])

        return event

    def _get_emoji(self, source: str) -> str:
        """Get emoji for activity source."""
        emoji_map = {
            'construction': '🚧',
            'film': '🎬',
            'event': '🎉'
        }
        return emoji_map.get(source, '📍')

    def _parse_datetime(self, date_str: Any) -> datetime:
        """
        Parse datetime string to datetime object.

        Args:
            date_str: Date string or datetime object

        Returns:
            datetime object or None if parsing fails
        """
        if isinstance(date_str, datetime):
            return date_str

        try:
            # Try ISO format
            return datetime.fromisoformat(str(date_str).replace('Z', '+00:00'))
        except Exception as e:
            logger.warning(f"Failed to parse date: {date_str}, error: {e}")
            return None


# Singleton instance
calendar_service = CalendarService()
