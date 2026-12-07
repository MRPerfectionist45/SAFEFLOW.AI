from pathlib import Path
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles


from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.dashboard import router as dashboard_router
from app.api.health import router as health_router
from app.api.processing import router as processing_router

from app.core.config import settings
from app.core.logging_config import configure_logging, get_logger
from app.db.database import init_db

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s", settings.app_name)
    init_db()
    logger.info("Database initialization completed")
    yield
    logger.info("Shutting down %s", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    description="AI-powered crowd monitoring and analytics platform.",
    version="0.1.0",
    debug=settings.debug,
    lifespan=lifespan,
)

app.include_router(dashboard_router)
app.include_router(processing_router)
app.include_router(health_router, prefix=settings.api_v1_prefix)

# Frontend configuration
PROJECT_ROOT = Path(__file__).resolve().parents[1]

FRONTEND_DIR = PROJECT_ROOT / "frontend"

# Serve CSS and JavaScript
app.mount(
    "/static",
    StaticFiles(directory=FRONTEND_DIR / "static"),
    name="static",
)

# Dashboard page
@app.get("/dashboard", tags=["Frontend"])
def dashboard():
    return FileResponse(
        FRONTEND_DIR / "index.html"
    )

@app.get("/", tags=["Root"])
def root():
    return {
        "message": "Welcome to SAFEFLOW.AI",
        "status": "running",
        "version": "0.1.0",
        "docs": "/docs",
    }
