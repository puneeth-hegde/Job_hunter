"""
lever_service.py
----------------
Queries the Lever Postings API v0 (public, no auth).

FIX BUG 5: Uses server-side location= query parameter instead of fetching
all jobs and filtering locally. This dramatically reduces data transfer
for companies with hundreds of global openings.

Location filter is case-sensitive on Lever's side — we pass exact city name.
When location is "any", we skip the parameter and return all jobs.
"""

import httpx
import asyncio
import logging

logger = logging.getLogger(__name__)

LEVER_BASE = "https://api.lever.co/v0/postings/{slug}"
BATCH_SIZE = 10


async def fetch_company_jobs(
    slug: str,
    company_name: str,
    role: str,
    location: str,
) -> list[dict]:
    """
    Fetch published jobs for one Lever company.
    Uses server-side location filter when location is not "any".
    Filters by role title locally (Lever has no server-side text search).
    Returns empty list on any error — never raises.
    """
    url = LEVER_BASE.format(slug=slug)

    # Build query params — use server-side location filter when possible
    params: dict = {"mode": "json"}
    if location.lower() != "any":
        # Lever location filter is case-sensitive
        # We pass the exact value the user selected (e.g. "Bangalore")
        params["location"] = location

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, params=params)
            if response.status_code != 200:
                logger.debug(
                    "Lever %s returned %s", slug, response.status_code
                )
                return []
            jobs = response.json()
            if not isinstance(jobs, list):
                return []
    except Exception as exc:
        logger.debug("Lever %s fetch error: %s", slug, exc)
        return []

    results = []
    for job in jobs:
        title: str = job.get("text", "") or ""
        categories: dict = job.get("categories") or {}
        job_location: str = categories.get("location", "") or ""
        hosted_url: str = job.get("hostedUrl", "") or ""

        if not hosted_url:
            continue

        # Role keyword match — local filter (Lever has no server-side text search)
        if role.lower() not in title.lower():
            continue

        results.append({
            "company_name": company_name,
            "job_title": title,
            "location": job_location,
            "career_url": hosted_url,
            "source": "lever",
        })

    return results


async def search_lever_all(
    companies: list[dict],
    role: str,
    location: str,
) -> list[dict]:
    """
    Query all companies in the registry that use Lever.
    Processes in batches of BATCH_SIZE.
    """
    all_results: list[dict] = []

    for i in range(0, len(companies), BATCH_SIZE):
        batch = companies[i : i + BATCH_SIZE]
        tasks = [
            fetch_company_jobs(c["slug"], c["name"], role, location)
            for c in batch
            if c.get("slug")
        ]
        if not tasks:
            continue

        batch_results = await asyncio.gather(*tasks, return_exceptions=True)

        for result in batch_results:
            if isinstance(result, list):
                all_results.extend(result)

    return all_results
