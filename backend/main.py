"""
main.py
-------
FastAPI application entry point.

Uses lifespan context manager (modern FastAPI pattern) to initialize
the async database on startup. This is required for SQLAlchemy async —
Base.metadata.create_all must be called via async engine.
"""

from contextlib import asynccontextmanager
import logging
import os
from pathlib import Path
from dotenv import load_dotenv

# Load backend/.env BEFORE anything else — must happen before any os.getenv() call.
# Use an absolute path so launching from repo root or backend/ behaves the same.
BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env")

# Suppress httpx request logging — it prints full URLs including API keys
logging.getLogger("httpx").setLevel(logging.WARNING)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from .database import init_db
from .routers import search, results, seen

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Run startup tasks before the app begins serving requests."""
    logger.info("Initializing database...")
    await init_db()
    logger.info("Database ready.")
    yield
    # Shutdown tasks here if needed


app = FastAPI(
    title="Job Hunter API",
    description="Find new job openings. Never see the same listing twice.",
    version="1.0.0",
    lifespan=lifespan,
)

# ── Security Middleware ──────────────────────────────────────────────────────
# Trust localhost only for X-Forwarded-* headers
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["127.0.0.1", "localhost", "*.localhost"],
)

# CORS configuration — restrict to localhost in production
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Content-Type"],
)

# Compress responses over 1KB
app.add_middleware(GZipMiddleware, minimum_size=1000)

# ── Routes ───────────────────────────────────────────────────────────────────

app.include_router(search.router, prefix="/api")
app.include_router(results.router, prefix="/api")
app.include_router(seen.router, prefix="/api")


@app.get("/api/health")
async def health():
    return {"status": "ok"}