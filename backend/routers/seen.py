"""
routers/seen.py
---------------
POST  /api/seen          — Mark a job as seen permanently
GET   /api/seen          — Get count of seen jobs
DELETE /api/seen         — Clear entire seen list
DELETE /api/seen/{id}    — Remove one specific seen job

FIX BUG 6: This router was completely absent from the original blueprint.
"""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from ..database import get_db
from ..models import SeenJob
from ..schemas import MarkSeenRequest, SeenCountResponse, DeleteSeenResponse

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/seen", response_model=SeenCountResponse)
async def mark_seen(
    body: MarkSeenRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Permanently marks a job URL as seen.
    Called when user clicks "Open Career Page".
    This URL will never appear in search results again.
    """
    # Check if already exists
    existing = await db.execute(
        select(SeenJob).where(SeenJob.career_url == body.career_url)
    )
    if existing.scalar_one_or_none():
        # Already marked — idempotent, just return current count
        pass
    else:
        db.add(SeenJob(
            career_url=body.career_url,
            company_name=body.company_name,
            job_title=body.job_title,
            first_seen=datetime.now(timezone.utc).isoformat(),
        ))
        await db.commit()

    # Return updated count
    count_result = await db.execute(select(func.count(SeenJob.id)))
    count = count_result.scalar_one()

    return SeenCountResponse(count=count)


@router.get("/seen", response_model=SeenCountResponse)
async def get_seen_count(
    db: AsyncSession = Depends(get_db),
):
    """Returns the total count of permanently seen jobs."""
    result = await db.execute(select(func.count(SeenJob.id)))
    count = result.scalar_one()
    return SeenCountResponse(count=count)


@router.delete("/seen", response_model=DeleteSeenResponse)
async def clear_all_seen(
    db: AsyncSession = Depends(get_db),
):
    """
    Clears the entire seen jobs list.
    All previously-seen jobs will reappear in future searches.
    Use with caution — this cannot be undone.
    """
    result = await db.execute(delete(SeenJob))
    await db.commit()
    deleted = result.rowcount

    return DeleteSeenResponse(
        deleted=deleted,
        message=f"Cleared {deleted} seen jobs. All jobs will reappear in future searches.",
    )


@router.delete("/seen/{seen_id}", response_model=DeleteSeenResponse)
async def delete_one_seen(
    seen_id: int,
    db: AsyncSession = Depends(get_db),
):
    """
    Remove one specific job from the seen list.
    That job will reappear in the next search.
    """
    existing = await db.execute(
        select(SeenJob).where(SeenJob.id == seen_id)
    )
    job = existing.scalar_one_or_none()

    if not job:
        raise HTTPException(status_code=404, detail="Seen job not found")

    await db.delete(job)
    await db.commit()

    return DeleteSeenResponse(
        deleted=1,
        message=f"Removed 1 seen job. It will reappear in future searches.",
    )
