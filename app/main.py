import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.core.deps import close_http_client
from app.routers import hazard_api, mcp_api

# Setup logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("j_resilience_gis_api")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup actions
    logger.info("Initializing J-Resilience GIS API service...")
    yield
    # Shutdown actions
    logger.info("Shutting down J-Resilience GIS API service...")
    await close_http_client()
    logger.info("Resources cleaned up successfully.")

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register endpoints under API_PREFIX
app.include_router(hazard_api.router, prefix=settings.API_PREFIX, tags=["hazard"])
app.include_router(mcp_api.router, prefix=settings.API_PREFIX, tags=["mcp"])

@app.get("/health", tags=["health"])
async def health_check():
    """
    Health check endpoint to verify service status.
    """
    return {
        "status": "ok",
        "project": settings.PROJECT_NAME,
        "version": settings.VERSION
    }
