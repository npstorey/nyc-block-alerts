# Deployment Guide

This guide covers deploying NYC Block Alerts to production.

## Prerequisites

- NYC Geoclient API credentials (https://developer.cityofnewyork.us/)
- SendGrid API key (https://sendgrid.com/)
- PostgreSQL database with PostGIS extension
- Redis instance
- Domain name (optional but recommended)

## Deployment Options

### Option 1: Docker Compose (Recommended for Development)

1. Clone the repository:
```bash
git clone <repository-url>
cd nyc-block-alerts
```

2. Create `.env` file:
```bash
cp config/.env.example .env
# Edit .env with your credentials
```

3. Start all services:
```bash
docker-compose up -d
```

4. Initialize database:
```bash
docker-compose exec web python backend/db/init_db.py
```

5. Access the application:
- Web UI: http://localhost:8000
- API docs: http://localhost:8000/docs

### Option 2: Heroku

1. Install Heroku CLI and login:
```bash
heroku login
```

2. Create new Heroku app:
```bash
heroku create nyc-block-alerts
```

3. Add PostgreSQL and Redis addons:
```bash
heroku addons:create heroku-postgresql:mini
heroku addons:create heroku-redis:mini
```

4. Enable PostGIS:
```bash
heroku pg:psql
=> CREATE EXTENSION postgis;
=> \q
```

5. Set environment variables:
```bash
heroku config:set NYC_GEOCLIENT_APP_ID=your_app_id
heroku config:set NYC_GEOCLIENT_APP_KEY=your_app_key
heroku config:set SENDGRID_API_KEY=your_sendgrid_key
heroku config:set FROM_EMAIL=noreply@yourdomain.com
heroku config:set SECRET_KEY=$(openssl rand -hex 32)
heroku config:set BASE_URL=https://your-app.herokuapp.com
```

6. Create `Procfile`:
```
web: uvicorn backend.api.main:app --host 0.0.0.0 --port $PORT
worker: celery -A backend.workers.celery_app worker --loglevel=info
beat: celery -A backend.workers.celery_app beat --loglevel=info
```

7. Deploy:
```bash
git push heroku main
```

8. Scale workers:
```bash
heroku ps:scale web=1 worker=1 beat=1
```

9. Initialize database:
```bash
heroku run python backend/db/init_db.py
```

### Option 3: Railway

1. Install Railway CLI:
```bash
npm install -g @railway/cli
railway login
```

2. Initialize project:
```bash
railway init
```

3. Add PostgreSQL and Redis:
```bash
railway add postgresql
railway add redis
```

4. Set environment variables via Railway dashboard

5. Deploy:
```bash
railway up
```

### Option 4: Fly.io

1. Install flyctl:
```bash
curl -L https://fly.io/install.sh | sh
```

2. Create app:
```bash
fly launch
```

3. Add PostgreSQL:
```bash
fly postgres create
fly postgres attach <postgres-app-name>
```

4. Add Redis (via Upstash):
```bash
fly redis create
```

5. Deploy:
```bash
fly deploy
```

## Post-Deployment Setup

### 1. Initialize Database

Run the database initialization script:
```bash
python backend/db/init_db.py
```

### 2. Test Geocoding

Test that the NYC Geoclient API is working:
```bash
python -c "
from backend.services.geocoding import geocoding_service
import asyncio
result = asyncio.run(geocoding_service.geocode_address('123 Main St, Brooklyn, NY'))
print(f'Success: {result.is_valid()}')
print(f'Block ID: {result.block_id}')
"
```

### 3. Test Email

Send a test email:
```bash
python -c "
from backend.services.email import email_service
success = email_service.send_email(
    to_email='your@email.com',
    subject='Test Email',
    html_content='<p>This is a test</p>'
)
print(f'Email sent: {success}')
"
```

### 4. Trigger ETL Jobs Manually

To populate initial data:
```bash
# Construction permits
celery -A backend.workers.celery_app call backend.workers.etl_construction.fetch_construction_permits

# Film permits
celery -A backend.workers.celery_app call backend.workers.etl_film.fetch_film_permits

# Events
celery -A backend.workers.celery_app call backend.workers.etl_events.fetch_permitted_events
```

## Environment Variables Reference

Required:
- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `NYC_GEOCLIENT_APP_ID` - NYC Geoclient API app ID
- `NYC_GEOCLIENT_APP_KEY` - NYC Geoclient API app key
- `SENDGRID_API_KEY` - SendGrid API key
- `FROM_EMAIL` - Sender email address
- `SECRET_KEY` - Secret key for token generation
- `BASE_URL` - Base URL of your application

Optional:
- `NYC_OPEN_DATA_APP_TOKEN` - NYC Open Data app token (for higher rate limits)
- `DIGEST_TIME_HOUR` - Hour to send daily digest (default: 7)
- `DIGEST_LOOKAHEAD_DAYS` - Days ahead to include in digest (default: 7)
- `ENVIRONMENT` - Environment name (development/production)

## Monitoring

### Check Celery Tasks

View running tasks:
```bash
celery -A backend.workers.celery_app inspect active
```

View scheduled tasks:
```bash
celery -A backend.workers.celery_app inspect scheduled
```

### Check ETL Job Status

Query the database:
```sql
SELECT job_type, status, completed_at, records_processed, records_inserted
FROM etl_jobs
ORDER BY completed_at DESC
LIMIT 10;
```

### Check User Count

```sql
SELECT
    COUNT(*) as total_users,
    COUNT(*) FILTER (WHERE verified = TRUE) as verified_users,
    COUNT(*) FILTER (WHERE active = TRUE) as active_users
FROM users;
```

### Check Activity Count

```sql
SELECT
    source,
    COUNT(*) as count,
    MIN(start_date) as earliest,
    MAX(start_date) as latest
FROM block_activities
GROUP BY source;
```

## Troubleshooting

### Geocoding Fails

- Verify NYC Geoclient API credentials
- Check API quota limits
- Enable fallback geocoding: `USE_GEOCODING_FALLBACK=true`

### Emails Not Sending

- Verify SendGrid API key
- Check sender email is verified in SendGrid
- Review SendGrid dashboard for bounces/blocks

### ETL Jobs Failing

- Check NYC Open Data API status
- Verify network connectivity
- Review ETL job error messages in database
- Check Celery worker logs

### Database Connection Issues

- Verify DATABASE_URL is correct
- Ensure PostGIS extension is installed
- Check database user permissions

## Scaling

### Horizontal Scaling

- Add more Celery workers: `heroku ps:scale worker=3`
- Add more web dynos: `heroku ps:scale web=2`

### Database Optimization

- Create additional indexes for common queries
- Enable connection pooling
- Consider read replicas for high traffic

### Caching

- Cache geocoding results to reduce API calls
- Cache user lookups by token
- Use Redis for session storage

## Security Checklist

- [ ] Strong SECRET_KEY generated
- [ ] HTTPS enabled (SSL certificate)
- [ ] Database credentials secured
- [ ] API keys stored as environment variables
- [ ] CORS configured properly
- [ ] Rate limiting enabled
- [ ] Input validation on all endpoints
- [ ] SQL injection protection (SQLAlchemy ORM)
- [ ] XSS protection in templates

## Backup Strategy

### Database Backups

Heroku (automatic):
```bash
heroku pg:backups:capture
heroku pg:backups:download
```

Manual:
```bash
pg_dump $DATABASE_URL > backup.sql
```

### Configuration Backup

Backup environment variables:
```bash
heroku config --shell > .env.backup
```

## Cost Optimization

### Free Tier Options

- Heroku: 1 web, 1 worker (requires credit card)
- Railway: $5/month credit included
- SendGrid: 100 emails/day free
- NYC APIs: Free with registration

### Paid Tier Recommendations

- Heroku Standard-1X: $25/month (for production)
- PostgreSQL Standard-0: $50/month
- SendGrid Essentials: $15/month (40k emails)

## Performance Metrics

Track these metrics:
- Email open rate
- Geocoding success rate
- ETL job completion time
- Database query performance
- API response times
- User retention rate

## Support

For issues:
1. Check logs: `heroku logs --tail`
2. Review error tracking (setup Sentry recommended)
3. Check NYC Open Data status
4. Verify third-party API status
