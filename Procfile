web: uvicorn backend.api.main:app --host 0.0.0.0 --port $PORT
worker: celery -A backend.workers.celery_app worker --loglevel=info
beat: celery -A backend.workers.celery_app beat --loglevel=info
