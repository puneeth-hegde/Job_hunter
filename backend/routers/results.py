"""
routers/results.py
------------------
GET /api/results

FIX BUG 6: This router was completely absent from the original blueprint.
FIX BUG 8: Applies seen_jobs filter at the DB query level using NOT IN subquery.

Now also returns session status so the frontend knows when each source is
truly done — including when sources are skipped due to missing API keys.
This is what fixes the infinite polling loop.
"""

import logging
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import SearchResult, SeenJob, SearchSession
from ..schemas import ResultsResponse, JobResult

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/results", response_model=ResultsResponse)
async def get_results(
    db: AsyncSession = Depends(get_db),
):
    """
    Returns all current search results filtered against the seen_jobs blacklist.
    Also returns per-source completion status so the frontend knows when
    to stop polling.

    sources_complete logic:
    - greenhouse / lever: always True after the POST /api/search returns
      (they are synchronous — done before the response)
    - serp: True when serp_done=1 OR serp_skipped=1 in search_session
    - apify: True when apify_done=1 OR apify_skipped=1 in search_session
    """

    # Get session status
    session_result = await db.execute(
        select(SearchSession).order_by(SearchSession.id.desc()).limit(1)
    )
    session = session_result.scalar_one_or_none()
    session_id = session.id if session else None

    serp_complete = True   # default True if no session row yet
    apify_complete = True

    if session:
        serp_complete = bool(session.serp_done or session.serp_skipped)
        apify_complete = bool(session.apify_done or session.apify_skipped)

    # Get results filtered against seen_jobs
    # Only exclude is_verified=2 (definitively dead — 404/410)
    # Show is_verified=0 (pending) and is_verified=1 (confirmed live)
    # This means jobs appear immediately rather than waiting for verification
    
    # FIX: Use LEFT JOIN instead of NOT IN subquery to avoid SQLite hang
    # NOT IN with subquery is slow/hangs in SQLite when result set is large
    from sqlalchemy import and_
    
    stmt = (
        select(SearchResult)
        .outerjoin(SeenJob, SearchResult.career_url == SeenJob.career_url)
        .where(and_(
            SearchResult.is_verified != 2,
            SeenJob.id.is_(None),  # Only jobs NOT in blacklist (left join found no match)
        ))
    )
    
    if session_id is not None:
        stmt = stmt.where(SearchResult.search_session_id == session_id)
    
    stmt = stmt.order_by(SearchResult.found_at.desc())

    result = await db.execute(stmt)
    jobs = result.scalars().unique().all()
    job_results = [JobResult.model_validate(j) for j in jobs]

    # Build history: previous occurrences of the same career_url across earlier sessions
    from collections import defaultdict

    career_urls = [j.career_url for j in jobs]
    history_map: dict[str, list] = defaultdict(list)
    if career_urls:
        hist_stmt = select(
            SearchResult.search_session_id,
            SearchResult.source,
            SearchResult.found_at,
            SearchResult.career_url,
        ).where(SearchResult.career_url.in_(career_urls)).order_by(SearchResult.found_at.desc())
        hist_rows = await db.execute(hist_stmt)
        for sid, src, found_at, url in hist_rows.all():
            history_map[url].append({"session_id": sid, "source": src, "found_at": found_at})

    # Attach history to each job result (excluding the current session occurrence as 'previous')
    for jr in job_results:
        all_hist = history_map.get(jr.career_url, [])
        # Exclude the current session entry from history if present
        jr.history = [h for h in all_hist if h.get("session_id") != session_id]

    sources = {j.source for j in jobs if j.source}
    sources_complete = {
        "greenhouse": True,           # always done — synchronous fast path
        "lever": True,                # always done — synchronous fast path
        "serp": serp_complete,        # done when background task finishes OR key missing
        "apify": apify_complete,      # done when background task finishes OR key missing
    }

    return ResultsResponse(
        results=job_results,
        total=len(job_results),
        sources_complete=sources_complete,
    )