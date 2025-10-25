"""FastAPI main application."""
import logging
from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
from backend.api.routes import subscribe, verify, manage, feed
from backend.config import settings

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="NYC Block Alerts",
    description="Daily notifications for NYC block activities",
    version="1.0.0"
)

# Mount static files
# app.mount("/static", StaticFiles(directory="frontend/static"), name="static")

# Setup templates
templates = Jinja2Templates(directory="frontend/templates")

# Include routers
app.include_router(subscribe.router)
app.include_router(verify.router)
app.include_router(manage.router)
app.include_router(feed.router)


@app.get("/", response_class=HTMLResponse)
async def landing_page(request: Request):
    """Landing page."""
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "base_url": settings.base_url}
    )


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "nyc-block-alerts"}


@app.on_event("startup")
async def startup_event():
    """Run on application startup."""
    logger.info("NYC Block Alerts API starting up...")
    logger.info(f"Environment: {settings.environment}")
    logger.info(f"Base URL: {settings.base_url}")


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown."""
    logger.info("NYC Block Alerts API shutting down...")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
