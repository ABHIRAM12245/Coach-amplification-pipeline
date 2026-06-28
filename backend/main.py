"""
FastAPI application entry point.

Responsibilities:
- Mount all routers under /api
- Configure CORS for the Vite dev server
- Run startup checks (DB init, storage dir)
- Expose /api/health for liveness checks
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import FRONTEND_URL, STORAGE_DIR, API_PORT
from .database import create_db_and_tables
from .routes import upload, sessions, download

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger(__name__)


# ── Startup / Shutdown ────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run once on startup before accepting requests."""
    from .config import BODY_LANGUAGE_ENABLED, OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL, VISION_MODEL, WHISPER_MODEL_SIZE
    logger.info("═" * 55)
    logger.info("  CoachClips API starting up")
    logger.info("═" * 55)
    create_db_and_tables()
    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    logger.info(f"Storage:      {STORAGE_DIR}")
    logger.info(f"Whisper:      {WHISPER_MODEL_SIZE}")
    logger.info(f"AI model:     {OPENAI_MODEL}")
    logger.info(f"Vision:       {'enabled (' + VISION_MODEL + ')' if BODY_LANGUAGE_ENABLED and VISION_MODEL else 'disabled'}")
    logger.info(f"API base:     {OPENAI_BASE_URL or 'https://api.openai.com (default)'}")
    logger.info(f"API key:      {'✓ set (' + OPENAI_API_KEY[:12] + '...)' if OPENAI_API_KEY else '✗ NOT SET — running in mock mode'}")
    logger.info(f"API docs:     http://localhost:{API_PORT}/docs")
    logger.info("═" * 55)
    yield
    logger.info("CoachClips API shutting down")


# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="CoachClips — AI Coaching Highlight Generator",
    description="Upload a coaching session. Get a highlight reel, transcript, and summary.",
    version="1.0.0-mvp",
    lifespan=lifespan,
)

# CORS — allow Vite dev server (5173) and any local variations
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        FRONTEND_URL,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(upload.router,   prefix="/api", tags=["Upload"])
app.include_router(sessions.router, prefix="/api", tags=["Sessions"])
app.include_router(download.router, prefix="/api", tags=["Download"])


# ── Health ────────────────────────────────────────────────────────────────────
@app.get("/api/health", tags=["Health"])
async def health_check():
    """Liveness endpoint — returns 200 when the API is ready."""
    return {"status": "ok", "version": "1.0.0-mvp"}
