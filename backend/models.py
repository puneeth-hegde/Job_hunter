"""
models.py
---------
All four database tables.
Using SQLAlchemy 2.0 mapped_column style for full async compatibility.
"""

from sqlalchemy import Integer, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base


class CompanyRegistry(Base):
    """
    Every company using Greenhouse or Lever.
    Replaces the fragile companies.json file.
    verified=1 means the token/slug has been confirmed to return real jobs.
    verified=0 means auto-discovered — not yet confirmed.
    """
    __tablename__ = "company_registry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    ats: Mapped[str] = mapped_column(Text, nullable=False)        # 'greenhouse' | 'lever'
    token: Mapped[str | None] = mapped_column(Text, nullable=True)   # Greenhouse board token
    slug: Mapped[str | None] = mapped_column(Text, nullable=True)    # Lever company slug
    categories: Mapped[str] = mapped_column(Text, default="[]")      # JSON array string
    locations: Mapped[str] = mapped_column(Text, default="[]")       # JSON array string
    size: Mapped[str] = mapped_column(Text, default="unknown")        # startup|midsize|enterprise|unknown
    verified: Mapped[int] = mapped_column(Integer, default=0)         # 0=unverified, 1=verified
    added_at: Mapped[str | None] = mapped_column(Text, nullable=True)

    __table_args__ = (
        UniqueConstraint("ats", "token", name="uq_ats_token"),
        UniqueConstraint("ats", "slug", name="uq_ats_slug"),
    )


class SeenJob(Base):
    """
    Permanent blacklist of every job URL you have ever opened.
    Never expires. Only cleared manually.
    """
    __tablename__ = "seen_jobs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    career_url: Mapped[str] = mapped_column(Text, nullable=False)
    company_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    job_title: Mapped[str | None] = mapped_column(Text, nullable=True)
    first_seen: Mapped[str | None] = mapped_column(Text, nullable=True)


class SearchResult(Base):
    """
    Current search session results.
    Cleared at the start of every new search.
    is_verified: 0=pending, 1=URL loads (200), 2=URL dead/error
    NOTE: is_verified=1 means the URL returns 200, NOT that the job is open.
    Some ATS platforms show "role closed" pages that still return 200.
    
    NEW: experience field to track required experience level
    """
    __tablename__ = "search_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    search_session_id: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    company_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    job_title: Mapped[str | None] = mapped_column(Text, nullable=True)
    location: Mapped[str | None] = mapped_column(Text, nullable=True)
    career_url: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    source: Mapped[str | None] = mapped_column(Text, nullable=True)  # greenhouse|lever|serp|apify|linkedin|indeed|careersites
    is_verified: Mapped[int] = mapped_column(Integer, default=0)
    experience_level: Mapped[str | None] = mapped_column(Text, nullable=True)  # entry|mid|senior|any
    salary_range: Mapped[str | None] = mapped_column(Text, nullable=True)  # optional salary info
    found_at: Mapped[str | None] = mapped_column(Text, nullable=True)


class SearchCooldown(Base):
    """
    Simple rate-limiter. Prevents burning SerpAPI + Apify credits.
    One row per search. Last row checked against 30-second window.
    """
    __tablename__ = "search_cooldown"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    searched_at: Mapped[str | None] = mapped_column(Text, nullable=True)


class SearchSession(Base):
    """
    Tracks background task completion for the current search.
    One row — deleted and recreated at the start of every new search.

    serp_skipped=1  → no SERP_API_KEY set, treat as immediately complete.
    apify_skipped=1 → no APIFY_API_KEY set, treat as immediately complete.
    serp_done=1     → SerpAPI background task finished (results saved or empty).
    apify_done=1    → Apify background task finished (results saved or empty).

    Frontend reads this via GET /api/results so it knows exactly when
    all four sources are truly finished and polling can stop cleanly.
    """
    __tablename__ = "search_session"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    serp_done: Mapped[int] = mapped_column(Integer, default=0)
    apify_done: Mapped[int] = mapped_column(Integer, default=0)
    serp_skipped: Mapped[int] = mapped_column(Integer, default=0)
    apify_skipped: Mapped[int] = mapped_column(Integer, default=0)
    started_at: Mapped[str | None] = mapped_column(Text, nullable=True)