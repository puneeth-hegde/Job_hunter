"""
apify_service.py
----------------
FIX BUG 1: auto_add_company called with explicit db parameter.
FIX BUG 4: All DB operations go through the async session — no sync I/O in async.
           The asyncio.sleep() polling loop correctly yields control to the event loop.

Apify targets large enterprise career pages (Amazon, Google, Infosys, etc.)
that are NOT on Greenhouse or Lever.

Apify run takes 30–90 seconds. This is a background task — the user sees
Greenhouse + Lever results immediately while Apify runs.
"""

import httpx
import asyncio
import os
import logging
from sqlalchemy.ext.asyncio import AsyncSession

from .company_registry import auto_add_company, extract_identifier
from .greenhouse_service import fetch_company_jobs as gh_fetch
from .lever_service import fetch_company_jobs as lv_fetch
from .query_builder import build_apify_query
from .serp_service import _extract_company_name

logger = logging.getLogger(__name__)

APIFY_RUN_URL = (
    "https://api.apify.com/v2/acts/apify~google-search-scraper/runs"
)
APIFY_STATUS_URL = "https://api.apify.com/v2/actor-runs/{run_id}"
APIFY_DATASET_URL = "https://api.apify.com/v2/datasets/{dataset_id}/items"

POLL_INTERVAL_SECONDS = 10
MAX_WAIT_SECONDS = 120


async def search_apify(
    db: AsyncSession,   # FIX BUG 1: db always passed in, never created here
    role: str,
    category: str,
    location: str,
    size: str,
    experience: str,
) -> list[dict]:
    """
    Run Apify Google Search Scraper asynchronously.
    Polls for completion every POLL_INTERVAL_SECONDS.
    Times out after MAX_WAIT_SECONDS and returns whatever was collected.
    """
    api_key = os.getenv("APIFY_API_KEY", "")
    if not api_key:
        logger.warning("APIFY_API_KEY not set — skipping Apify search")
        return []

    query = build_apify_query(role, category, location, size)

    # ── Step 1: Start the run asynchronously ─────────────────────────────────
    run_id: str | None = None
    dataset_id: str | None = None

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                APIFY_RUN_URL,
                params={"token": api_key},
                json={
                    "queries": query,
                    "resultsPerPage": 10,
                    "maxPagesPerQuery": 1,
                    "languageCode": "en",
                    "countryCode": "in",
                },
            )
            if resp.status_code not in (200, 201):
                logger.warning("Apify run start failed: %s", resp.status_code)
                return []
            run_data = resp.json()
            run_id = run_data["data"]["id"]
            dataset_id = run_data["data"]["defaultDatasetId"]
    except Exception as exc:
        logger.warning("Apify start error: %s", exc)
        return []

    # ── Step 2: Poll for completion ───────────────────────────────────────────
    # FIX BUG 4: asyncio.sleep() correctly yields to the event loop.
    # This does NOT block — other coroutines run while we wait.
    elapsed = 0
    succeeded = False

    while elapsed < MAX_WAIT_SECONDS:
        await asyncio.sleep(POLL_INTERVAL_SECONDS)
        elapsed += POLL_INTERVAL_SECONDS

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                status_resp = await client.get(
                    APIFY_STATUS_URL.format(run_id=run_id),
                    params={"token": api_key},
                )
                status_data = status_resp.json()
                run_status: str = status_data["data"]["status"]

                if run_status == "SUCCEEDED":
                    succeeded = True
                    break
                if run_status in ("FAILED", "ABORTED", "TIMED-OUT"):
                    logger.warning("Apify run %s: %s", run_id, run_status)
                    return []
        except Exception as exc:
            logger.debug("Apify poll error: %s", exc)
            continue

    if not succeeded:
        logger.warning("Apify run timed out after %ss", elapsed)
        return []

    # ── Step 3: Fetch dataset results ─────────────────────────────────────────
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            data_resp = await client.get(
                APIFY_DATASET_URL.format(dataset_id=dataset_id),
                params={"token": api_key, "format": "json"},
            )
            items = data_resp.json()
            if not isinstance(items, list):
                return []
    except Exception as exc:
        logger.warning("Apify dataset fetch error: %s", exc)
        return []

    # ── Step 4: Process results ───────────────────────────────────────────────
    results: list[dict] = []
    seen_combos: set[tuple] = set()

    for item in items:
        url: str = item.get("url", "") or ""
        title: str = item.get("title", "") or ""
        if not url or not title:
            continue

        company_name = _extract_company_name(title, url)

        # If Apify found a Greenhouse URL — use API directly
        if "boards.greenhouse.io" in url or "greenhouse.io" in url:
            token = extract_identifier(url, "greenhouse.io")
            if token:
                await auto_add_company(
                    db=db,
                    name=company_name,
                    ats="greenhouse",
                    token=token,
                )
                direct_jobs = await gh_fetch(token, company_name, role, location)
                for job in direct_jobs:
                    combo = (job["company_name"].lower(), job["job_title"].lower())
                    if combo not in seen_combos:
                        seen_combos.add(combo)
                        results.append(job)
            continue

        # If Apify found a Lever URL — use API directly
        if "lever.co" in url:
            slug = extract_identifier(url, "lever.co")
            if slug:
                await auto_add_company(
                    db=db,
                    name=company_name,
                    ats="lever",
                    slug=slug,
                )
                direct_jobs = await lv_fetch(slug, company_name, role, location)
                for job in direct_jobs:
                    combo = (job["company_name"].lower(), job["job_title"].lower())
                    if combo not in seen_combos:
                        seen_combos.add(combo)
                        results.append(job)
            continue

        # Custom career page — use URL directly
        combo = (company_name.lower(), title.lower())
        if combo not in seen_combos:
            seen_combos.add(combo)
            results.append({
                "company_name": company_name,
                "job_title": title,
                "location": location if location != "any" else "",
                "career_url": url,
                "source": "apify",
            })

    logger.info("Apify returned %d results", len(results))
    return results