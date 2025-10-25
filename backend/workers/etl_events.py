"""ETL worker for NYC permitted events."""
import logging
import httpx
from datetime import datetime, timedelta
from typing import List, Dict, Any
from sqlalchemy.dialects.postgresql import insert
from backend.workers.celery_app import app
from backend.db.database import SessionLocal
from backend.models.activity import BlockActivity
from backend.models.etl_job import ETLJob
from backend.services.geocoding import geocoding_service
from backend.config import settings

logger = logging.getLogger(__name__)


@app.task(name="backend.workers.etl_events.fetch_permitted_events")
def fetch_permitted_events():
    """
    Fetch permitted events from NYC Open Data.

    Dataset: NYC Permitted Event Information (tvpp-9vvx)
    Runs daily to fetch events from the next 30 days.
    """
    db = SessionLocal()

    # Create ETL job record
    etl_job = ETLJob(
        job_type="event",
        status="running"
    )
    db.add(etl_job)
    db.commit()

    try:
        # Fetch events for next 30 days
        today = datetime.now().strftime("%Y-%m-%d")
        future_date = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")

        logger.info(f"Fetching permitted events from {today} to {future_date}")

        # Fetch events
        events = fetch_events_from_api(today, future_date)
        logger.info(f"Fetched {len(events)} permitted events")

        # Process and store events
        inserted = 0
        updated = 0

        for event in events:
            try:
                result = process_event(db, event)
                if result == "inserted":
                    inserted += 1
                elif result == "updated":
                    updated += 1
            except Exception as e:
                logger.error(f"Error processing event {event.get('event_id')}: {e}")
                continue

        # Update ETL job record
        etl_job.status = "completed"
        etl_job.completed_at = datetime.now()
        etl_job.records_processed = len(events)
        etl_job.records_inserted = inserted
        etl_job.records_updated = updated
        db.commit()

        logger.info(f"Events ETL completed: {inserted} inserted, {updated} updated")

    except Exception as e:
        logger.error(f"Events ETL failed: {e}")
        etl_job.status = "failed"
        etl_job.completed_at = datetime.now()
        etl_job.error_message = str(e)
        db.commit()
        raise

    finally:
        db.close()


def fetch_events_from_api(start_date: str, end_date: str) -> List[Dict[str, Any]]:
    """
    Fetch permitted events from NYC Open Data API.

    Args:
        start_date: ISO date string (YYYY-MM-DD)
        end_date: ISO date string (YYYY-MM-DD)

    Returns:
        List of event dictionaries
    """
    all_events = []
    offset = 0
    limit = 1000

    while True:
        params = {
            "$limit": limit,
            "$offset": offset,
            "$order": "start_date_time ASC",
            "$where": f"start_date_time >= '{start_date}T00:00:00' AND start_date_time <= '{end_date}T23:59:59'"
        }

        # Add app token if configured
        if settings.nyc_open_data_app_token:
            params["$$app_token"] = settings.nyc_open_data_app_token

        response = httpx.get(
            settings.nyc_permitted_events_endpoint,
            params=params,
            timeout=30.0
        )

        if response.status_code != 200:
            logger.error(f"API error: {response.status_code}")
            break

        events = response.json()

        if not events:
            break

        all_events.extend(events)
        offset += limit

        # If we got fewer than limit, we've reached the end
        if len(events) < limit:
            break

    return all_events


def process_event(db, event: Dict[str, Any]) -> str:
    """
    Process a single permitted event and store in database.

    Args:
        db: Database session
        event: Event dictionary from API

    Returns:
        "inserted" or "updated"
    """
    event_id = event.get("event_id")

    # Get location
    event_location = event.get("event_location", "")
    event_borough = event.get("event_borough", "")

    # Build full address for geocoding
    location_parts = [event_location]
    if event_borough:
        location_parts.append(event_borough)
    location_parts.append("NY")

    location_address = ", ".join(filter(None, location_parts))

    # Try to geocode
    latitude = None
    longitude = None
    block_id = None

    if location_address and location_address != "NY":
        import asyncio
        try:
            geocode_result = asyncio.run(geocoding_service.geocode_address(location_address))
            if geocode_result.is_valid():
                latitude = geocode_result.latitude
                longitude = geocode_result.longitude
                block_id = geocode_result.block_id
        except Exception as e:
            logger.warning(f"Geocoding failed for {location_address}: {e}")

    # Parse dates
    start_date = parse_date(event.get("start_date_time"))
    end_date = parse_date(event.get("end_date_time"))

    # Build title
    event_name = event.get("event_name", "Permitted Event")
    event_type = event.get("event_type")

    if event_type and event_type != event_name:
        title = f"{event_name} ({event_type})"
    else:
        title = event_name

    # Build description
    description_parts = []

    if event_type:
        description_parts.append(f"Type: {event_type}")

    if event.get("event_agency"):
        description_parts.append(f"Agency: {event['event_agency']}")

    if event.get("event_borough"):
        description_parts.append(f"Borough: {event['event_borough']}")

    description = "\n".join(description_parts) if description_parts else None

    # Prepare activity data
    activity_data = {
        "source": "event",
        "external_id": str(event_id),
        "activity_type": event_type or "Event",
        "title": title,
        "description": description,
        "location_address": location_address if location_address != "NY" else event_location,
        "location_details": event_location,
        "location_block_id": block_id,
        "start_date": start_date,
        "end_date": end_date,
        "details": event,
        "updated_at": datetime.now()
    }

    # Add geometry if we have coordinates
    if latitude and longitude:
        activity_data["location_geometry"] = f"POINT({longitude} {latitude})"

    # Use INSERT ... ON CONFLICT UPDATE to handle duplicates
    stmt = insert(BlockActivity).values(**activity_data)
    stmt = stmt.on_conflict_do_update(
        index_elements=["source", "external_id"],
        set_={
            "activity_type": stmt.excluded.activity_type,
            "title": stmt.excluded.title,
            "description": stmt.excluded.description,
            "location_address": stmt.excluded.location_address,
            "location_details": stmt.excluded.location_details,
            "location_block_id": stmt.excluded.location_block_id,
            "start_date": stmt.excluded.start_date,
            "end_date": stmt.excluded.end_date,
            "details": stmt.excluded.details,
            "updated_at": datetime.now()
        }
    )

    # Check if this is an insert or update
    existing = db.query(BlockActivity).filter_by(
        source="event",
        external_id=str(event_id)
    ).first()

    db.execute(stmt)
    db.commit()

    return "updated" if existing else "inserted"


def parse_date(date_str: str) -> datetime:
    """Parse date string to datetime."""
    if not date_str:
        return None

    try:
        # Try ISO format
        return datetime.fromisoformat(date_str.replace("T", " ").replace("Z", ""))
    except Exception:
        try:
            # Try common formats
            for fmt in ["%Y-%m-%d", "%m/%d/%Y", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%dT%H:%M:%S.%f"]:
                try:
                    return datetime.strptime(date_str, fmt)
                except ValueError:
                    continue
        except Exception:
            pass

    return None
