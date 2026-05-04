"""
greenhouse_service.py
---------------------
Queries the Greenhouse Job Board API (public, no auth, not rate limited).
Fetches all jobs for a company then filters locally by role + location.
Greenhouse API does not support server-side keyword filtering — local filter is required.
Batched to avoid thundering-herd against many companies at once.
"""

import httpx
import asyncio
import logging

logger = logging.getLogger(__name__)

GREENHOUSE_BASE = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs"
BATCH_SIZE = 10  # Max concurrent requests to Greenhouse at once


async def fetch_company_jobs(
    token: str,
    company_name: str,
    role: str,
    location: str,
) -> list[dict]:
    """
    Fetch all published jobs for one Greenhouse company and filter locally.
    Returns empty list on any error — never raises, so one bad company
    doesn't kill the entire batch.
    """
    url = GREENHOUSE_BASE.format(token=token)
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, params={"content": "false"})
            if response.status_code != 200:
                logger.debug(
                    "Greenhouse %s returned %s", token, response.status_code
                )
                return []
            data = response.json()
    except Exception as exc:
        logger.debug("Greenhouse %s fetch error: %s", token, exc)
        return []

    results = []
    for job in data.get("jobs", []):
        title: str = job.get("title", "") or ""
        job_location: str = (job.get("location") or {}).get("name", "") or ""
        absolute_url: str = job.get("absolute_url", "") or ""

        if not absolute_url:
            continue

        # Role keyword match (case-insensitive substring)
        if role.lower() not in title.lower():
            continue

        # Location match — skip check if user selected "any"
        if location.lower() != "any" and location.lower() not in job_location.lower():
            continue

        results.append({
            "company_name": company_name,
            "job_title": title,
            "location": job_location,
            "career_url": absolute_url,
            "source": "greenhouse",
        })

    return results


async def search_greenhouse_all(
    companies: list[dict],
    role: str,
    location: str,
) -> list[dict]:
    """
    Query all companies in the registry that use Greenhouse.
    Processes in batches of BATCH_SIZE to avoid overwhelming the API.
    """
    all_results: list[dict] = []

    for i in range(0, len(companies), BATCH_SIZE):
        batch = companies[i : i + BATCH_SIZE]
        tasks = [
            fetch_company_jobs(c["token"], c["name"], role, location)
            for c in batch
            if c.get("token")
        ]
        if not tasks:
            continue

        batch_results = await asyncio.gather(*tasks, return_exceptions=True)

        for result in batch_results:
            if isinstance(result, list):
                all_results.extend(result)
            # Exceptions are silently dropped — one bad token doesn't stop the rest

    return all_results
