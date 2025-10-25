# NYC Block Alerts - MVP

Never be surprised by what's happening on your block. Get daily email alerts for construction, filming, street closures, and events on your NYC block.

## Features

- **Construction Alerts**: Street work, gas main repairs, and construction permits
- **Film Permits**: Movie and TV productions with parking restrictions
- **Events**: Block parties, street fairs, and permitted events
- **Calendar Integration**: Subscribe via iCal feed for your calendar apps

## Tech Stack

- **Backend**: Python 3.11+ with FastAPI
- **Database**: PostgreSQL with PostGIS extension
- **Task Queue**: Redis + Celery for daily ETL jobs
- **Email**: SendGrid for notifications
- **Frontend**: HTML/CSS/JavaScript (served by FastAPI)

## Data Sources

All data from NYC Open Data portal:
- Construction Permits: `tqtj-sjs8`
- Film Permits: `tg4x-b46p`
- Permitted Events: `tvpp-9vvx`

## Setup

### Prerequisites

- Python 3.11+
- PostgreSQL 14+ with PostGIS extension
- Redis 6+
- NYC Geoclient API key (free from https://developer.cityofnewyork.us/)
- SendGrid API key

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd nyc-block-alerts
```

2. Create virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp config/.env.example .env
# Edit .env with your configuration
```

5. Initialize database:
```bash
# Create database with PostGIS extension
psql -U postgres -c "CREATE DATABASE nyc_block_alerts;"
psql -U postgres -d nyc_block_alerts -c "CREATE EXTENSION postgis;"

# Run migrations
python backend/db/init_db.py
```

6. Run the application:
```bash
# Start FastAPI server
uvicorn backend.api.main:app --reload

# In another terminal, start Celery worker
celery -A backend.workers.celery_app worker --loglevel=info

# In another terminal, start Celery beat scheduler
celery -A backend.workers.celery_app beat --loglevel=info
```

## Development

### Project Structure

```
nyc-block-alerts/
├── backend/
│   ├── api/              # FastAPI routes
│   ├── services/         # Business logic (geocoding, email, calendar)
│   ├── workers/          # Celery tasks (ETL, digest generation)
│   ├── models/           # Database models
│   ├── db/               # Database schema and migrations
│   └── utils/            # Utilities (parsers, spatial queries)
├── frontend/             # HTML/CSS/JS files
├── tests/                # Test suite
├── config/               # Configuration files
└── requirements.txt      # Python dependencies
```

### Running Tests

```bash
pytest tests/
```

## Deployment

See [DEPLOYMENT.md](DEPLOYMENT.md) for production deployment instructions.

## API Endpoints

- `GET /` - Landing page
- `POST /subscribe` - Subscribe to notifications
- `GET /verify` - Verify email (token in URL)
- `GET /unsubscribe` - Unsubscribe (token in URL)
- `GET /manage` - Manage subscription (token in URL)
- `GET /feed/:token.ics` - iCal feed

## Privacy & Data

- Stores only email and address
- All data from NYC Open Data (public domain)
- Clear unsubscribe mechanism
- No data sharing or selling

## License

MIT License

## Contributing

Pull requests welcome! Please read CONTRIBUTING.md first.
