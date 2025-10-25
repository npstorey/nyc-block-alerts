"""Celery application configuration."""
from celery import Celery
from celery.schedules import crontab
from backend.config import settings

# Create Celery app
app = Celery(
    "nyc_block_alerts",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=[
        "backend.workers.etl_construction",
        "backend.workers.etl_film",
        "backend.workers.etl_events",
        "backend.workers.digest_generator"
    ]
)

# Configure Celery
app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="America/New_York",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=30 * 60,  # 30 minutes
    task_soft_time_limit=25 * 60,  # 25 minutes
)

# Configure periodic tasks (Celery Beat)
app.conf.beat_schedule = {
    # ETL tasks - run daily at 6 AM
    "fetch-construction-permits": {
        "task": "backend.workers.etl_construction.fetch_construction_permits",
        "schedule": crontab(hour=6, minute=0),
    },
    "fetch-film-permits": {
        "task": "backend.workers.etl_film.fetch_film_permits",
        "schedule": crontab(hour=6, minute=15),
    },
    "fetch-permitted-events": {
        "task": "backend.workers.etl_events.fetch_permitted_events",
        "schedule": crontab(hour=6, minute=30),
    },
    # Digest generation - run daily at 7 AM (after ETL completes)
    "generate-daily-digests": {
        "task": "backend.workers.digest_generator.generate_daily_digests",
        "schedule": crontab(hour=settings.digest_time_hour, minute=0),
    },
}

if __name__ == "__main__":
    app.start()
