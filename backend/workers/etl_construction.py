"""ETL worker for NYC construction permits."""
import logging
import httpx
from datetime import datetime, timedelta
from typing import List, Dict, Any
from sqlalchemy.dialects.postgresql import insert
from geoalchemy2.functions import ST_GeomFromText
from backend.workers.celery_app import app
from backend.db.database import SessionLocal
from backend.models.activity import BlockActivity
from backend.models.etl_job import ETLJob
from backend.services.geocoding import geocoding_service
from backend.config import settings

logger = logging.getLogger(__name__)


@app.task(name="backend.workers.etl_construction.fetch_construction_permits")
def fetch_construction_permits():
    """
    Fetch construction permits from NYC Open Data.

    Dataset: Street Construction Permits (tqtj-sjs8)
    Runs daily to fetch permits from the last 7 days.
    """
    db = SessionLocal()

    # Create ETL job record
    etl_job = ETLJob(
        job_type="construction",
        status="running"
    )
    db.add(etl_job)
    db.commit()

    try:
        # Calculate date range (last 7 days to catch updates)
        since_date = (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d")

        logger.info(f"Fetching construction permits since {since_date}")

        # Fetch permits
        permits = fetch_permits_from_api(since_date)
        logger.info(f"Fetched {len(permits)} construction permits")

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
                logger.error(f"Error processing permit {permit.get('permitnumber')}: {e}")
                continue

        # Update ETL job record
        etl_job.status = "completed"
        etl_job.completed_at = datetime.now()
        etl_job.records_processed = len(permits)
        etl_job.records_inserted = inserted
        etl_job.records_updated = updated
        db.commit()

        logger.info(f"Construction ETL completed: {inserted} inserted, {updated} updated")

    except Exception as e:
        logger.error(f"Construction ETL failed: {e}")
        etl_job.status = "failed"
        etl_job.completed_at = datetime.now()
        etl_job.error_message = str(e)
        db.commit()
        raise

    finally:
        db.close()


def fetch_permits_from_api(since_date: str) -> List[Dict[str, Any]]:
    """
    Fetch construction permits from NYC Open Data API.

    Args:
        since_date: ISO date string (YYYY-MM-DD)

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
            "$order": "permitissuedate DESC",
            "$where": f"permitissuedate >= '{since_date}'"
        }

        # Add app token if configured
        if settings.nyc_open_data_app_token:
            params["$$app_token"] = settings.nyc_open_data_app_token

        response = httpx.get(
            settings.nyc_construction_permits_endpoint,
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
    Process a single construction permit and store in database.

    Args:
        db: Database session
        permit: Permit dictionary from API

    Returns:
        "inserted" or "updated"
    """
    permit_number = permit.get("permitnumber")

    # Build location string from street names
    location_parts = []
    if permit.get("onstreetname"):
        location_parts.append(permit["onstreetname"])
    if permit.get("fromstreetname") and permit.get("tostreetname"):
        location_parts.append(f"between {permit['fromstreetname']} and {permit['tostreetname']}")
    elif permit.get("fromstreetname"):
        location_parts.append(f"near {permit['fromstreetname']}")

    location_address = " ".join(location_parts) if location_parts else None

    # Try to get geometry from API or geocode
    latitude = None
    longitude = None
    block_id = None

    # Check if permit has geometry
    if permit.get("latitude") and permit.get("longitude"):
        latitude = float(permit["latitude"])
        longitude = float(permit["longitude"])
    elif location_address:
        # Geocode the location (async wrapper not needed here in sync context)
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
    start_date = parse_date(permit.get("issuedworkstartdate"))
    end_date = parse_date(permit.get("issuedworkenddate"))

    # Build title
    permit_type = permit.get("permittypedesc", "Construction")
    title = f"{permit_type} on {location_address}" if location_address else permit_type

    # Prepare activity data
    activity_data = {
        "source": "construction",
        "external_id": permit_number,
        "activity_type": permit.get("permittypedesc"),
        "title": title,
        "description": permit.get("permitpurposecomments"),
        "location_address": location_address,
        "location_details": location_address,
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
        source="construction",
        external_id=permit_number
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
            for fmt in ["%Y-%m-%d", "%m/%d/%Y", "%Y-%m-%dT%H:%M:%S"]:
                try:
                    return datetime.strptime(date_str, fmt)
                except ValueError:
                    continue
        except Exception:
            pass

    return None
