# NYC Block Alerts - Project Summary

## Overview

NYC Block Alerts is a complete MVP web service that lets NYC residents subscribe to daily email notifications about everything happening on their block: construction permits, film shoots, street events, and more. All data is sourced from NYC Open Data and updated daily.

## What Was Built

### 1. Database Layer (PostgreSQL with PostGIS)

**Location**: `backend/db/`

- Complete schema with spatial indexing for efficient geographic queries
- Four main tables:
  - `users` - Subscriber information with geocoded addresses
  - `block_activities` - All permits and events from NYC Open Data
  - `notifications_sent` - Deduplication log for sent notifications
  - `etl_jobs` - ETL job tracking and monitoring
- PostGIS spatial functions for block matching
- Database initialization scripts and migration support

**Key Features**:
- Spatial indexing for fast geographic queries
- Auto-updating timestamps
- Unique constraints for data integrity
- Optimized indexes for common query patterns

### 2. NYC Data Integration (ETL Pipeline)

**Location**: `backend/workers/`

Three separate ETL workers fetch data from NYC Open Data:

#### Construction Permits (`etl_construction.py`)
- Dataset: Street Construction Permits (tqtj-sjs8)
- Fetches permits from last 7 days daily
- Geocodes locations from street names
- Tracks permit start/end dates

#### Film Permits (`etl_film.py`)
- Dataset: Film Permits (tg4x-b46p)
- Fetches upcoming film shoots (next 30 days)
- Parses free-text parking restrictions
- Extracts street locations from "between X and Y" format

#### Permitted Events (`etl_events.py`)
- Dataset: NYC Permitted Event Information (tvpp-9vvx)
- Fetches upcoming events (next 30 days)
- Includes block parties, street fairs, festivals
- Geocodes event locations

**Key Features**:
- Automatic deduplication using INSERT...ON CONFLICT
- Progress tracking in database
- Error handling and retry logic
- Scheduled to run daily at 6 AM

### 3. Geocoding Service

**Location**: `backend/services/geocoding.py`

- Primary: NYC Geoclient API integration
- Fallback: OpenStreetMap Nominatim
- Returns normalized addresses, coordinates, and block IDs
- Block matching using NYC's BBL (Borough-Block-Lot) system

**Key Features**:
- Validates all NYC addresses before subscription
- Determines "block_id" for activity matching
- Graceful fallback when primary API fails
- Caches results to minimize API calls

### 4. Email Notification System

**Location**: `backend/services/email.py`

- SendGrid integration for transactional emails
- Two email types:
  1. **Verification Email** - Sent on signup
  2. **Daily Digest** - Sent every morning with block activities
- HTML email templates with responsive design
- Deduplication prevents repeat notifications

**Daily Digest Features**:
- Groups activities by type (construction/film/events)
- Shows upcoming (next 7 days) and ongoing activities
- Formatted dates and location details
- Manage subscription and unsubscribe links

### 5. Calendar Integration (iCal Feed)

**Location**: `backend/services/calendar.py`

- Generates personalized iCal feeds per user
- Each activity becomes a calendar event
- Compatible with:
  - Apple Calendar
  - Google Calendar
  - Microsoft Outlook
  - Any iCalendar-compatible app

**Feed Features**:
- Includes activities from past 30 days and future 90 days
- Auto-updates when calendar app refreshes
- Categories by activity type
- Full location and description in events

### 6. Web Application (FastAPI)

**Location**: `backend/api/`

Complete REST API with web interface:

#### Endpoints:
- `GET /` - Landing page with subscription form
- `POST /subscribe` - Create new subscription
- `GET /verify` - Email verification handler
- `GET /manage` - Subscription management page
- `POST /manage/update` - Update email address
- `GET /unsubscribe` - Unsubscribe from notifications
- `POST /resubscribe` - Reactivate subscription
- `GET /feed/{token}.ics` - Personal iCal feed
- `GET /health` - Health check endpoint

**Key Features**:
- Form validation and error handling
- Secure token-based authentication
- CSRF protection
- Responsive HTML templates

### 7. Frontend Templates

**Location**: `frontend/templates/`

Clean, accessible HTML templates:
- `base.html` - Base template with consistent styling
- `index.html` - Landing page with subscription form
- `subscribe_result.html` - Confirmation page
- `verify_result.html` - Email verification success
- `manage.html` - Subscription management dashboard
- `unsubscribe_result.html` - Unsubscribe confirmation
- `error.html` - Generic error page

**Design**:
- Mobile-responsive
- Clean, modern UI
- No JavaScript dependencies (works everywhere)
- Accessible (semantic HTML, proper labels)

### 8. Background Task System (Celery)

**Location**: `backend/workers/celery_app.py`

Celery with Redis backend for:
- Daily ETL jobs (6 AM)
- Daily digest generation (7 AM)
- Asynchronous email sending
- Job monitoring and error tracking

**Scheduled Tasks**:
```python
6:00 AM - Fetch construction permits
6:15 AM - Fetch film permits
6:30 AM - Fetch permitted events
7:00 AM - Generate and send daily digests
```

### 9. Deployment Configuration

**Docker Compose** (`docker-compose.yml`):
- PostgreSQL with PostGIS
- Redis
- FastAPI web service
- Celery worker
- Celery beat (scheduler)

**Heroku Ready** (`Procfile`):
- Web dyno configuration
- Worker dyno for Celery
- Beat dyno for scheduling

**Deployment Guides**:
- Docker Compose (development)
- Heroku (production)
- Railway (alternative)
- Fly.io (alternative)

### 10. Testing Suite

**Location**: `tests/`

Unit tests for:
- Geocoding service
- Email formatting
- Address parsing utilities
- Date handling

**Run with**:
```bash
pytest tests/
```

## Project Structure

```
nyc-block-alerts/
├── backend/
│   ├── api/                    # FastAPI application
│   │   ├── main.py            # Main app entry point
│   │   └── routes/            # API route handlers
│   ├── db/                     # Database layer
│   │   ├── schema.sql         # Complete database schema
│   │   ├── database.py        # SQLAlchemy configuration
│   │   └── init_db.py         # Database initialization
│   ├── models/                 # SQLAlchemy ORM models
│   │   ├── user.py
│   │   ├── activity.py
│   │   ├── notification.py
│   │   └── etl_job.py
│   ├── services/               # Business logic services
│   │   ├── geocoding.py       # NYC Geoclient API integration
│   │   ├── email.py           # SendGrid email service
│   │   └── calendar.py        # iCal feed generation
│   ├── workers/                # Celery background tasks
│   │   ├── celery_app.py      # Celery configuration
│   │   ├── etl_construction.py
│   │   ├── etl_film.py
│   │   ├── etl_events.py
│   │   └── digest_generator.py
│   ├── utils/                  # Utility functions
│   └── config.py              # Application configuration
├── frontend/
│   └── templates/              # Jinja2 HTML templates
├── tests/                      # Test suite
├── config/
│   └── .env.example           # Environment variables template
├── docker-compose.yml          # Docker orchestration
├── Dockerfile                  # Container configuration
├── Procfile                    # Heroku deployment
├── requirements.txt            # Python dependencies
├── README.md                   # Setup instructions
├── DEPLOYMENT.md               # Production deployment guide
├── CONTRIBUTING.md             # Contribution guidelines
└── PROJECT_SUMMARY.md          # This file
```

## Technology Stack

### Backend
- **Python 3.11+** - Programming language
- **FastAPI** - Modern web framework
- **SQLAlchemy** - ORM for database operations
- **Celery** - Distributed task queue
- **Redis** - Message broker and cache

### Database
- **PostgreSQL 14+** - Relational database
- **PostGIS** - Spatial database extension

### External APIs
- **NYC Geoclient API** - Address geocoding and validation
- **NYC Open Data API** - Permit and event data
- **SendGrid** - Email delivery service

### Frontend
- **Jinja2** - Template engine
- **HTML/CSS** - Responsive web design

### Deployment
- **Docker** - Containerization
- **Docker Compose** - Multi-container orchestration
- **Heroku/Railway/Fly.io** - Cloud hosting platforms

## Key Features Implemented

### For Users
✅ Subscribe with any NYC address
✅ Email verification
✅ Daily digest emails
✅ Activity categories (construction/film/events)
✅ Manage subscription (update email)
✅ Easy unsubscribe
✅ Calendar feed (iCal) integration

### For Administrators
✅ Automatic daily data updates
✅ ETL job monitoring
✅ Error tracking and logging
✅ Health check endpoints
✅ Database performance optimization

### Data Sources
✅ Construction permits (tqtj-sjs8)
✅ Film permits (tg4x-b46p)
✅ Permitted events (tvpp-9vvx)

## Quick Start

### Development with Docker Compose

```bash
# 1. Clone repository
git clone <repo-url>
cd nyc-block-alerts

# 2. Set up environment
cp config/.env.example .env
# Edit .env with your API keys

# 3. Start all services
docker-compose up -d

# 4. Initialize database
docker-compose exec web python backend/db/init_db.py

# 5. Access application
open http://localhost:8000
```

### Manual Setup

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Set up PostgreSQL with PostGIS
createdb nyc_block_alerts
psql -d nyc_block_alerts -c "CREATE EXTENSION postgis;"

# 4. Initialize database
python backend/db/init_db.py

# 5. Start services
# Terminal 1: Web server
uvicorn backend.api.main:app --reload

# Terminal 2: Celery worker
celery -A backend.workers.celery_app worker --loglevel=info

# Terminal 3: Celery beat
celery -A backend.workers.celery_app beat --loglevel=info
```

## Environment Variables Required

```bash
# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/nyc_block_alerts

# Redis
REDIS_URL=redis://localhost:6379/0

# NYC Geoclient API (get from https://developer.cityofnewyork.us/)
NYC_GEOCLIENT_APP_ID=your_app_id
NYC_GEOCLIENT_APP_KEY=your_app_key

# SendGrid (get from https://sendgrid.com/)
SENDGRID_API_KEY=your_sendgrid_key
FROM_EMAIL=noreply@yourdomain.com

# Application
BASE_URL=http://localhost:8000
SECRET_KEY=generate-random-string-here
```

## Testing the Application

### 1. Subscribe to Alerts
1. Go to http://localhost:8000
2. Enter a NYC address (e.g., "123 Main St, Brooklyn, NY")
3. Enter your email
4. Check email for verification link
5. Click link to verify

### 2. Trigger ETL Jobs Manually
```bash
# Fetch construction permits
celery -A backend.workers.celery_app call backend.workers.etl_construction.fetch_construction_permits

# Fetch film permits
celery -A backend.workers.celery_app call backend.workers.etl_film.fetch_film_permits

# Fetch events
celery -A backend.workers.celery_app call backend.workers.etl_events.fetch_permitted_events
```

### 3. Generate Test Digest
```python
from backend.workers.digest_generator import send_test_digest
send_test_digest("your@email.com")
```

### 4. Access Calendar Feed
1. Go to manage page (link in verification email)
2. Copy iCal feed URL
3. Add to your calendar app

## What's NOT Included (Future Enhancements)

These were deliberately left out of the MVP:
- ❌ SMS notifications (requires Twilio)
- ❌ User accounts with login (token-based management only)
- ❌ Real-time/instant alerts (daily digest only)
- ❌ Multiple addresses per user
- ❌ Mobile app
- ❌ Activity filtering (receive all types)
- ❌ Push notifications
- ❌ Historical activity view
- ❌ Admin dashboard UI
- ❌ Analytics/reporting UI

## Performance Characteristics

### Expected Load
- 1,000 users = ~1,000 emails/day
- ETL jobs process ~500-2,000 records/day
- Database grows ~100 MB/month
- API responds in <200ms for most requests

### Scalability
- Horizontal scaling: Add more Celery workers
- Database: Add read replicas if needed
- Caching: Redis for geocoding results
- Email: SendGrid handles millions/month

## Security Features

✅ Secure token-based authentication
✅ No passwords stored (token-only access)
✅ Email verification required
✅ SQL injection protection (SQLAlchemy ORM)
✅ XSS protection (template escaping)
✅ HTTPS ready (configure in production)
✅ Environment variables for secrets
✅ No user data shared or sold

## Monitoring & Maintenance

### Database Queries

Check user count:
```sql
SELECT COUNT(*) FROM users WHERE verified = TRUE AND active = TRUE;
```

Check recent activities:
```sql
SELECT source, COUNT(*) FROM block_activities
WHERE start_date >= NOW() - INTERVAL '7 days'
GROUP BY source;
```

Check ETL job status:
```sql
SELECT * FROM etl_jobs ORDER BY completed_at DESC LIMIT 10;
```

### Logs

View Celery logs:
```bash
celery -A backend.workers.celery_app events
```

View web logs:
```bash
heroku logs --tail  # On Heroku
docker-compose logs -f web  # On Docker
```

## Cost Estimation

### Free Tier (Suitable for Testing)
- Heroku Eco ($5/month for web, $5/month for worker)
- PostgreSQL Mini (free on Heroku)
- Redis Mini (free on Heroku)
- SendGrid (100 emails/day free)
- NYC APIs (free)

**Total: ~$10/month for small deployment**

### Production Tier (100+ users)
- Heroku Standard ($25/month web + $25/month worker)
- PostgreSQL Standard-0 ($50/month)
- Redis Standard ($15/month)
- SendGrid Essentials ($15/month for 40k emails)

**Total: ~$130/month for production**

## Success Criteria

The MVP is successful if:
- ✅ Users can subscribe with any NYC address
- ✅ Email verification works
- ✅ Daily digests are sent automatically
- ✅ Data is fetched from all 3 NYC Open Data sources
- ✅ Activities are correctly matched to blocks
- ✅ Calendar feeds work in major calendar apps
- ✅ Users can manage and unsubscribe easily
- ✅ System runs unattended for 30+ days
- ✅ Email open rate >30%
- ✅ Unsubscribe rate <5%

## Next Steps

### Week 1-2: Beta Testing
1. Deploy to Heroku/Railway
2. Subscribe 10-20 beta testers
3. Monitor for issues
4. Gather feedback

### Week 3-4: Public Launch
1. Fix bugs from beta
2. Optimize email content based on feedback
3. Add more data sources if needed
4. Launch to public

### Month 2-3: Enhancements
1. Add SMS notifications (Twilio)
2. Build admin dashboard
3. Add activity filtering
4. Implement analytics

### Future: Scale & Expand
1. Support other cities (if they have similar data)
2. Mobile app (React Native)
3. Community features
4. API for developers

## Documentation

- **README.md** - Setup and installation
- **DEPLOYMENT.md** - Production deployment guide
- **CONTRIBUTING.md** - How to contribute
- **PROJECT_SUMMARY.md** - This document

## Support & Contact

For issues:
1. Check logs first
2. Review documentation
3. Open GitHub issue
4. Contact maintainers

## License

MIT License - See LICENSE file

---

**Built with ❤️ for NYC residents who want to stay informed about their neighborhoods.**
