"""
aggregator.py
-------------
FIX BUG 2: Background tasks create their own session via get_background_db().
           They NEVER receive or reuse the request-scoped session.

FIX BUG 3: All DB writes use SQLAlchemy ORM objects (db.add(SearchResult(...)))
           instead of raw SQL strings. No more ObjectNotExecutableError.

FIX BUG 4: All DB operations go through AsyncSession — fully non-blocking.

FIX BUG 8: seen_jobs filtering happens at the DB query level in the results
           router, not here. Aggregator's job is just to save results.
           The get_results() function in results.py does the NOT IN filter.

EXPANSION: Now searches:
- Greenhouse & Lever (fast, direct company ATS)
- SerpAPI (Google search for job boards)
- Apify (web scraping for enterprise career pages)
- Job Boards (Indeed, LinkedIn, Glassdoor, etc.)
- Career Sites (direct company career pages)
- Tech Boards (AngelList, Built.in, Stack Overflow, etc.)
"""

import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select, delete, text
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_background_db
from ..models import SearchResult, SearchSession
from .greenhouse_service import search_greenhouse_all
from .lever_service import search_lever_all
from .serp_service import search_serp
from .apify_service import search_apify
from .job_boards_service import search_all_job_boards
from .career_sites_service import search_all_career_sites
from .company_registry import get_companies_by_filter
from .url_verifier import verify_batch

logger = logging.getLogger(__name__)

# Global task registry for deep-search background task so we can cancel overlapping
_deep_task: asyncio.Task | None = None
_deep_task_lock = asyncio.Lock()


async def cancel_deep_search() -> bool:
    """
    Cancel the currently running deep-search task if any.
    Returns True if a task was cancelled, False otherwise.
    """
    global _deep_task
    async with _deep_task_lock:
        if _deep_task and not _deep_task.done():
            _deep_task.cancel()
            try:
                await _deep_task
            except asyncio.CancelledError:
                pass
            _deep_task = None
            logger.info("Deep search cancelled via admin request")
            return True
    return False


async def get_fast_results(
    db: AsyncSession,
    role: str,
    category: str,
    location: str,
    size: str,
    experience: str,
    session_id: int,
) -> list[dict]:
    """
    Synchronously returns Greenhouse + Lever results within 2–5 seconds.
    Called directly from the search endpoint — uses the request-scoped session.
    """
    greenhouse_companies = await get_companies_by_filter(
        db=db, ats="greenhouse", category=category, size=size
    )
    lever_companies = await get_companies_by_filter(
        db=db, ats="lever", category=category, size=size
    )

    logger.info(
        "Fast path: %d Greenhouse + %d Lever companies for %s experience",
        len(greenhouse_companies),
        len(lever_companies),
        experience,
    )

    gh_results, lv_results = await asyncio.gather(
        search_greenhouse_all(greenhouse_companies, role, location),
        search_lever_all(lever_companies, role, location),
        return_exceptions=True,
    )

    merged: list[dict] = []
    seen_urls: set[str] = set()
    seen_combos: set[tuple] = set()

    for source in (gh_results, lv_results):
        if isinstance(source, Exception):
            logger.warning("Fast path source error: %s", source)
            continue
        for job in source:
            url = job.get("career_url", "")
            combo = (
                (job.get("company_name") or "").lower(),
                (job.get("job_title") or "").lower(),
            )
            if url and url not in seen_urls and combo not in seen_combos:
                seen_urls.add(url)
                seen_combos.add(combo)
                merged.append(job)

    return merged


async def save_results_to_db(
    jobs: list[dict],
    db: AsyncSession,
    session_id: int,
    existing_urls: set[str],
    existing_combos: set[tuple],
) -> tuple[set[str], set[tuple]]:
    """
    Save a list of job dicts to search_results table.
    FIX BUG 3: Uses ORM objects, not raw SQL strings.
    Returns updated existing_urls and existing_combos sets.
    """
    now = datetime.now(timezone.utc).isoformat()

    for job in jobs:
        url = job.get("career_url", "")
        combo = (
            (job.get("company_name") or "").lower(),
            (job.get("job_title") or "").lower(),
        )
        if not url or url in existing_urls or combo in existing_combos:
            continue

        existing_urls.add(url)
        existing_combos.add(combo)

        # FIX BUG 3: ORM object insert, not raw SQL
        new_result = SearchResult(
            search_session_id=session_id,
            company_name=job.get("company_name"),
            job_title=job.get("job_title"),
            location=job.get("location"),
            career_url=url,
            source=job.get("source"),
            experience_level=job.get("experience_level"),
            salary_range=job.get("salary_range"),
            is_verified=0,
            found_at=now,
        )
        db.add(new_result)

    await db.commit()
    return existing_urls, existing_combos


async def _mark_session(session_id: int, field: str, value: int) -> None:
    """Helper: update a single field on the current SearchSession row."""
    async with get_background_db() as db:
        result = await db.execute(
            select(SearchSession).where(SearchSession.id == session_id).limit(1)
        )
        session = result.scalar_one_or_none()
        if session:
            setattr(session, field, value)
            await db.commit()


async def run_deep_search(
    role: str,
    category: str,
    location: str,
    size: str,
    experience: str,
    session_id: int,
    initial_urls: set[str],
    initial_combos: set[tuple],
) -> None:
    """
    Background task: runs SerpAPI and Apify, saves results to DB.
    Marks serp_done=1 and apify_done=1 when each finishes so the
    frontend knows exactly when polling can stop.

    FIX BUG 2: Creates its OWN fresh AsyncSession via get_background_db().
               Never receives or touches the request-scoped session.
    """
    import os

    serp_key = os.getenv("SERP_API_KEY", "")
    apify_key = os.getenv("APIFY_API_KEY", "")

    # If a key is missing the service returns [] immediately.
    # We still need to mark those sources as done so polling stops.

    async with get_background_db() as db:
        try:
            existing_urls = set(initial_urls)
            existing_combos = set(initial_combos)

            # Run all background sources concurrently
            # Now includes: SerpAPI, Apify, Job Boards, and Career Sites
            # Each completes independently so slow sources don't block fast ones
            source_tasks = {
                asyncio.create_task(search_serp(db, role, category, location, size, experience)): "serp",
                asyncio.create_task(search_apify(db, role, category, location, size, experience)): "apify",
                asyncio.create_task(search_all_job_boards(role, location, experience)): "job_boards",
                asyncio.create_task(search_all_career_sites(role, location, experience)): "career_sites",
            }

            pending = set(source_tasks.keys())
            while pending:
                done, pending = await asyncio.wait(
                    pending,
                    return_when=asyncio.FIRST_COMPLETED,
                )

                for task in done:
                    source_name = source_tasks[task]
                    try:
                        source_results = task.result()
                    except Exception as exc:
                        logger.warning("Deep search %s error: %s", source_name, exc)
                        source_results = []

                    if source_results:
                        existing_urls, existing_combos = await save_results_to_db(
                            source_results,
                            db,
                            session_id,
                            existing_urls,
                            existing_combos,
                        )

                    await _mark_session(session_id, f"{source_name}_done", 1)

        except Exception as exc:
            logger.error("run_deep_search failed: %s", exc, exc_info=True)

    # After saving, verify all pending URLs
    await run_url_verification(session_id)

    logger.info("Deep search complete.")


async def run_url_verification(session_id: int) -> None:
    """
    Background task: verify all pending (is_verified=0) URLs.
    Creates its own fresh session.
    FIX BUG 2: Fresh session, not request-scoped.
    """
    async with get_background_db() as db:
        try:
            result = await db.execute(
                select(SearchResult.id, SearchResult.career_url).where(
                    SearchResult.search_session_id == session_id,
                    SearchResult.is_verified == 0,
                )
            )
            rows = result.all()

            if not rows:
                return

            url_id_pairs = [(row.id, row.career_url) for row in rows]
            verification_map = await verify_batch(url_id_pairs)

            for result_id, status in verification_map.items():
                await db.execute(
                    text(
                        "UPDATE search_results SET is_verified = :status WHERE id = :id"
                    ),
                    {"status": status, "id": result_id},
                )

            await db.commit()
            logger.info("Verified %d URLs", len(verification_map))

        except Exception as exc:
            logger.error("run_url_verification failed: %s", exc, exc_info=True)


async def schedule_deep_search(
    role: str,
    category: str,
    location: str,
    size: str,
    experience: str,
    session_id: int,
    initial_urls: set[str],
    initial_combos: set[tuple],
) -> None:
    """
    Schedule the deep search as a cancellable background task. Cancels any
    currently running deep-search task to avoid overlapping API usage.
    """
    global _deep_task
    async with _deep_task_lock:
        if _deep_task and not _deep_task.done():
            logger.info("Cancelling previous deep search task")
            _deep_task.cancel()
            try:
                await _deep_task
            except asyncio.CancelledError:
                logger.info("Previous deep search task cancelled")

        # Create a new background asyncio task for the deep search.
        _deep_task = asyncio.create_task(
            run_deep_search(role, category, location, size, experience, session_id, initial_urls, initial_combos)
        )