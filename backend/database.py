"""
database.py
-----------
FIX BUG 4: Uses SQLAlchemy async engine throughout.
All DB operations are non-blocking — safe inside async FastAPI + background tasks.
FIX BUG 2: get_db() yields async session for request handlers.
            get_background_db() creates a fresh session for background tasks —
            never shares the request-scoped session.
"""

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase
from contextlib import asynccontextmanager
from pathlib import Path

# Keep DB location stable regardless of where uvicorn is launched from.
# This avoids creating separate DB files for repo root vs backend/ CWD.
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "job_hunter.db"
DATABASE_URL = f"sqlite+aiosqlite:///{DB_PATH}"

engine = create_async_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False,
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    pass


# ── Dependency for FastAPI request handlers ──────────────────────────────────
async def get_db() -> AsyncSession:
    """Yields a scoped async session for use in request handlers only."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


# ── Context manager for background tasks ────────────────────────────────────
# FIX BUG 2: Background tasks call this to get a FRESH session.
# They never receive the request-scoped session.
@asynccontextmanager
async def get_background_db():
    """Creates a fresh async session for background tasks."""
    session = AsyncSessionLocal()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


# ── Create all tables on startup ─────────────────────────────────────────────
async def init_db():
    async with engine.begin() as conn:
        from . import models  # noqa: F401 — ensures models are registered
        await conn.run_sync(Base.metadata.create_all)

        # Lightweight migration for existing local databases.
        # Older installs won't have search_session_id yet; add it so searches
        # can be scoped to a single session and stale background tasks can't
        # leak into later searches.
        result = await conn.exec_driver_sql("PRAGMA table_info(search_results)")
        columns = {row[1] for row in result}
        
        # Add missing columns one by one
        if "search_session_id" not in columns:
            await conn.exec_driver_sql(
                "ALTER TABLE search_results ADD COLUMN search_session_id INTEGER NOT NULL DEFAULT 0"
            )
        if "experience_level" not in columns:
            await conn.exec_driver_sql(
                "ALTER TABLE search_results ADD COLUMN experience_level TEXT"
            )
        if "salary_range" not in columns:
            await conn.exec_driver_sql(
                "ALTER TABLE search_results ADD COLUMN salary_range TEXT"
            )

        # Remove UNIQUE constraint on career_url if present (SQLite requires table rebuild)
        try:
            index_rows = [r for r in await conn.exec_driver_sql("PRAGMA index_list('search_results')")]
            unique_idx = None
            for r in index_rows:
                # PRAGMA index_list returns: seq, name, unique, origin, partial
                name = r[1]
                unique = r[2]
                if unique:
                    info_rows = [ir for ir in await conn.exec_driver_sql(f"PRAGMA index_info('{name}')")]
                    for ir in info_rows:
                        # index_info returns: seqno, cid, name
                        colname = ir[2]
                        if colname == "career_url":
                            unique_idx = name
                            break
                if unique_idx:
                    break

            if unique_idx:
                # Rebuild table without unique constraint on career_url
                await conn.exec_driver_sql(
                    """
                    CREATE TABLE IF NOT EXISTS search_results_new (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        search_session_id INTEGER NOT NULL DEFAULT 0,
                        company_name TEXT,
                        job_title TEXT,
                        location TEXT,
                        career_url TEXT NOT NULL,
                        source TEXT,
                        is_verified INTEGER DEFAULT 0,
                        experience_level TEXT,
                        salary_range TEXT,
                        found_at TEXT
                    )
                    """
                )
                await conn.exec_driver_sql(
                    """INSERT OR IGNORE INTO search_results_new 
                    (id, search_session_id, company_name, job_title, location, career_url, source, is_verified, experience_level, salary_range, found_at) 
                    SELECT id, COALESCE(search_session_id, 0), company_name, job_title, location, career_url, source, is_verified, experience_level, salary_range, found_at 
                    FROM search_results"""
                )
                await conn.exec_driver_sql("DROP TABLE IF EXISTS search_results")
                await conn.exec_driver_sql("ALTER TABLE search_results_new RENAME TO search_results")
        except Exception:
            # If anything goes wrong here, don't block startup — leave DB as-is.
            pass
