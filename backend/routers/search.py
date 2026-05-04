"""
routers/search.py
-----------------
POST /api/search

FIX BUG 6: This router was completely absent from the original blueprint.
FIX BUG 7: Implements search_cooldown check that was described but never coded.

Flow:
1. Check cooldown — reject if last search was < 30 seconds ago
2. Clear previous search_results
3. Load company registry, run Greenhouse + Lever immediately
4. Save fast results to DB
5. Return fast results to frontend (user sees jobs in ~3 seconds)
6. Launch background tasks for SerpAPI + Apify + URL verification
"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import SearchResult, SearchCooldown, SearchSession
from ..schemas import SearchRequest, SearchResponse, JobResult
from ..services.aggregator import get_fast_results, save_results_to_db, run_deep_search
from ..services.aggregator import schedule_deep_search, cancel_deep_search
from ..models import SearchCooldown

logger = logging.getLogger(__name__)
router = APIRouter()

COOLDOWN_SECONDS = 30  # Minimum time between searches


@router.post("/search", response_model=SearchResponse)
async def trigger_search(
    body: SearchRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    """
    Trigger a new job search.
    Returns Greenhouse + Lever results immediately.
    SerpAPI and Apify run in the background.
    """

    # ── Step 1: Cooldown check ────────────────────────────────────────────────
    # FIX BUG 7: cooldown is actually checked here (it was never checked before)
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=COOLDOWN_SECONDS)
    cutoff_str = cutoff.isoformat()

    recent = await db.execute(
        select(SearchCooldown)
        .where(SearchCooldown.searched_at >= cutoff_str)
        .order_by(SearchCooldown.id.desc())
        .limit(1)
    )
    if recent.scalar_one_or_none():
        raise HTTPException(
            status_code=429,
            detail=f"Please wait {COOLDOWN_SECONDS} seconds between searches to protect API credits.",
        )

    # ── Step 2: Record this search in cooldown table ──────────────────────────
    now_str = datetime.now(timezone.utc).isoformat()
    db.add(SearchCooldown(searched_at=now_str))

    # ── Step 3: Create a new session row so background tasks can mark themselves done.
    # Mark sources as skipped=1 if their API key is not set.
    # The frontend treats skipped=1 as immediately complete.
    import os
    serp_key = os.getenv("SERP_API_KEY", "")
    apify_key = os.getenv("APIFY_API_KEY", "")
    session_row = SearchSession(
        serp_done=0,
        apify_done=0,
        serp_skipped=1 if not serp_key else 0,
        apify_skipped=1 if not apify_key else 0,
        started_at=now_str,
    )
    db.add(session_row)
    await db.flush()
    session_id = session_row.id
    await db.commit()

    # ── Step 4: Get fast results from Greenhouse + Lever ─────────────────────
    fast_jobs = await get_fast_results(
        db=db,
        role=body.role,
        category=body.category.value,
        location=body.location.value,
        size=body.size.value,
        experience=body.experience.value,
        session_id=session_id,
    )

    # ── Step 5: Save fast results to DB ──────────────────────────────────────
    seen_urls: set[str] = set()
    seen_combos: set[tuple] = set()
    seen_urls, seen_combos = await save_results_to_db(
        fast_jobs, db, session_id, seen_urls, seen_combos
    )

    # ── Step 6: Fetch saved results for this session with DB IDs for response ─
    result = await db.execute(select(SearchResult).where(SearchResult.search_session_id == session_id))
    saved = result.scalars().all()
    fast_results_out = [JobResult.model_validate(r) for r in saved]

    # ── Step 7: Launch background tasks ──────────────────────────────────────
    # FIX BUG 2: run_deep_search creates its own fresh session internally.
    # We pass only primitive data, not the db session.
    # Schedule cancellable deep-search background work (SerpAPI + Apify).
    from ..services.aggregator import schedule_deep_search

    await schedule_deep_search(
        body.role,
        body.category.value,
        body.location.value,
        body.size.value,
        body.experience.value,
        session_id,
        set(seen_urls),
        set(seen_combos),
    )

    return SearchResponse(
        status="started",
        fast_results=fast_results_out,
        message=f"Found {len(fast_results_out)} results from Greenhouse + Lever. "
                "SerpAPI and Apify results are loading in background.",
    )


@router.post('/cancel')
async def cancel_current_search():
    """Admin endpoint: cancel the currently running deep-search task."""
    cancelled = await cancel_deep_search()
    if cancelled:
        return {"cancelled": True, "message": "Deep search cancelled"}
    return {"cancelled": False, "message": "No running deep search"}


@router.post('/reset_cooldown')
async def reset_cooldown(db: AsyncSession = Depends(get_db)):
    """Admin: clear the search cooldown table so a new search can be started immediately."""
    await db.execute(delete(SearchCooldown))
    await db.commit()
    return {"reset": True}