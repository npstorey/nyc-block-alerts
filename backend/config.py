"""Application configuration."""
import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    """Application settings."""

    # Application
    app_name: str = "NYC Block Alerts"
    base_url: str = os.getenv("BASE_URL", "http://localhost:8000")
    secret_key: str = os.getenv("SECRET_KEY", "change-me-in-production")
    environment: str = os.getenv("ENVIRONMENT", "development")

    # Database
    database_url: str = os.getenv("DATABASE_URL", "postgresql://postgres:password@localhost:5432/nyc_block_alerts")

    # Redis
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # Celery
    celery_broker_url: str = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
    celery_result_backend: str = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/0")

    # NYC Geoclient API
    nyc_geoclient_app_id: str = os.getenv("NYC_GEOCLIENT_APP_ID", "")
    nyc_geoclient_app_key: str = os.getenv("NYC_GEOCLIENT_APP_KEY", "")

    # SendGrid
    sendgrid_api_key: str = os.getenv("SENDGRID_API_KEY", "")
    from_email: str = os.getenv("FROM_EMAIL", "noreply@example.com")
    from_name: str = os.getenv("FROM_NAME", "NYC Block Alerts")

    # NYC Open Data
    nyc_open_data_app_token: str = os.getenv("NYC_OPEN_DATA_APP_TOKEN", "")

    # Notification Settings
    digest_time_hour: int = int(os.getenv("DIGEST_TIME_HOUR", "7"))
    digest_lookahead_days: int = int(os.getenv("DIGEST_LOOKAHEAD_DAYS", "7"))

    # NYC Open Data Endpoints
    nyc_construction_permits_endpoint: str = "https://data.cityofnewyork.us/resource/tqtj-sjs8.json"
    nyc_film_permits_endpoint: str = "https://data.cityofnewyork.us/resource/tg4x-b46p.json"
    nyc_permitted_events_endpoint: str = "https://data.cityofnewyork.us/resource/tvpp-9vvx.json"

    # Geocoding fallback
    use_geocoding_fallback: bool = True  # Use Nominatim if NYC Geoclient fails

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
