"""ETL worker for NYC film permits."""
import logging
import httpx
import re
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


@app.task(name="backend.workers.etl_film.fetch_film_permits")
def fetch_film_permits():
    """
    Fetch film permits from NYC Open Data.

    Dataset: Film Permits (tg4x-b46p)
    Runs daily to fetch permits from the next 30 days.
    """
    db = SessionLocal()

    # Create ETL job record
    etl_job = ETLJob(
        job_type="film",
        status="running"
    )
    db.add(etl_job)
    db.commit()

    try:
        # Fetch permits for next 30 days
        today = datetime.now().strftime("%Y-%m-%d")
        future_date = (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d")

        logger.info(f"Fetching film permits from {today} to {future_date}")

        # Fetch permits
        permits = fetch_permits_from_api(today, future_date)
        logger.info(f"Fetched {len(permits)} film permits")

        # Process and store permits
        inserted = 0
        updated = 0

        for permit in permits:
            try:
                result = process_permit(db, permit)
                if result == "inserted":
                    inserted += 1
                elif result == "updated":
                    updated += 1
            except Exception as e:
                logger.error(f"Error processing film permit {permit.get('eventid')}: {e}")
                continue

        # Update ETL job record
        etl_job.status = "completed"
        etl_job.completed_at = datetime.now()
        etl_job.records_processed = len(permits)
        etl_job.records_inserted = inserted
        etl_job.records_updated = updated
        db.commit()

        logger.info(f"Film ETL completed: {inserted} inserted, {updated} updated")

    except Exception as e:
        logger.error(f"Film ETL failed: {e}")
        etl_job.status = "failed"
        etl_job.completed_at = datetime.now()
        etl_job.error_message = str(e)
        db.commit()
        raise

    finally:
        db.close()


def fetch_permits_from_api(start_date: str, end_date: str) -> List[Dict[str, Any]]:
    """
    Fetch film permits from NYC Open Data API.

    Args:
        start_date: ISO date string (YYYY-MM-DD)
        end_date: ISO date string (YYYY-MM-DD)

    Returns:
        List of permit dictionaries
    """
    all_permits = []
    offset = 0
    limit = 1000

    while True:
        params = {
            "$limit": limit,
            "$offset": offset,
            "$order": "startdatetime ASC",
            "$where": f"startdatetime >= '{start_date}T00:00:00' AND startdatetime <= '{end_date}T23:59:59'"
        }

        # Add app token if configured
        if settings.nyc_open_data_app_token:
            params["$$app_token"] = settings.nyc_open_data_app_token

        response = httpx.get(
            settings.nyc_film_permits_endpoint,
            params=params,
            timeout=30.0
        )

        if response.status_code != 200:
            logger.error(f"API error: {response.status_code}")
            break

        permits = response.json()

        if not permits:
            break

        all_permits.extend(permits)
        offset += limit

        # If we got fewer than limit, we've reached the end
        if len(permits) < limit:
            break

    return all_permits


def process_permit(db, permit: Dict[str, Any]) -> str:
    """
    Process a single film permit and store in database.

    Args:
        db: Database session
        permit: Permit dictionary from API

    Returns:
        "inserted" or "updated"
    """
    event_id = permit.get("eventid")

    # Parse parking location
    parking_held = permit.get("parkingheld", "")
    location_address = None
    latitude = None
    longitude = None
    block_id = None

    if parking_held:
        # Try to parse location from parking_held field
        # Example: "WEST 48 STREET between 6 AVENUE and 7 AVENUE"
        location_address = parse_parking_location(parking_held)

        # Try to geocode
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
    start_date = parse_date(permit.get("startdatetime"))
    end_date = parse_date(permit.get("enddatetime"))

    # Build title
    event_type = permit.get("eventtype", "Film Production")
    category = permit.get("category")
    if category and category != event_type:
        title = f"{category} - {event_type}"
    else:
        title = event_type

    # Build description
    description_parts = []
    if permit.get("subcategoryname"):
        description_parts.append(f"Type: {permit['subcategoryname']}")
    if parking_held:
        description_parts.append(f"Parking restrictions: {parking_held}")

    description = "\n".join(description_parts) if description_parts else None

    # Prepare activity data
    activity_data = {
        "source": "film",
        "external_id": str(event_id),
        "activity_type": event_type,
        "title": title,
        "description": description,
        "location_address": location_address,
        "location_details": parking_held,
        "location_block_id": block_id,
        "start_date": start_date,
        "end_date": end_date,
        "details": permit,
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
        source="film",
        external_id=str(event_id)
    ).first()

    db.execute(stmt)
    db.commit()

    return "updated" if existing else "inserted"


def parse_parking_location(parking_held: str) -> str:
    """
    Parse parking location from free-text field.

    Example: "WEST 48 STREET between 6 AVENUE and 7 AVENUE"
    Returns: "West 48 Street, Manhattan, NY"
    """
    # Clean up the text
    parking_held = parking_held.strip()

    # Try to extract street name and cross streets
    # Pattern: "STREET between FROM and TO"
    match = re.search(r"(.+?)\s+between\s+(.+?)\s+and\s+(.+)", parking_held, re.IGNORECASE)

    if match:
        street = match.group(1).strip()
        # Return just the main street with NYC added for geocoding
        return f"{street}, New York, NY"

    # If no "between" pattern, just return the text with NYC added
    return f"{parking_held}, New York, NY"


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
