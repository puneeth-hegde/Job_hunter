"""
serp_service.py
---------------
FIX BUG 1: Every call to auto_add_company now passes db explicitly.
           The db session is received as a parameter — never created here.
           Callers must use get_background_db() context manager.

FIX BUG 9: Requests num=10 (honest default) + one pagination call.
           Two SerpAPI credits per search. Documents limitation clearly.
"""

import httpx
import os
import logging
from sqlalchemy.ext.asyncio import AsyncSession

from .company_registry import auto_add_company, extract_identifier
from .greenhouse_service import fetch_company_jobs as gh_fetch
from .lever_service import fetch_company_jobs as lv_fetch
from .query_builder import build_serp_query

logger = logging.getLogger(__name__)

SERP_URL = "https://serpapi.com/search"


def _extract_company_name(title: str, url: str) -> str:
    """
    Extract a human-readable company name from a search result title or URL.
    Tries multiple patterns in decreasing reliability order.
    """
    # Pattern 1: "Role at Company" — most reliable
    if " at " in title:
        candidate = title.split(" at ")[-1].strip()
        if 2 < len(candidate) < 60 and "career" not in candidate.lower():
            return candidate

    # Pattern 2: "Role | Company Careers"
    if " | " in title:
        parts = [p.strip() for p in title.split(" | ")]
        for part in reversed(parts):
            if "career" not in part.lower() and 2 < len(part) < 60:
                return part

    # Pattern 3: "Company - Role"
    if " - " in title:
        candidate = title.split(" - ")[0].strip()
        if 2 < len(candidate) < 60 and "career" not in candidate.lower():
            return candidate

    # Fallback: extract from URL third segment
    try:
        parts = url.split("/")
        if len(parts) > 3:
            slug = parts[3].split("?")[0]
            if slug and len(slug) > 1 and slug not in ("embed", "v1", "boards"):
                return slug.replace("-", " ").title()
    except Exception:
        pass

    return "Unknown Company"


def _is_likely_job_page(title: str, url: str, role: str) -> bool:
    """
    Heuristic to filter out non-job pages (tutorials, definitions, blogs).
    Returns True if the page looks like a job posting.
    """
    t = (title or "").lower()
    u = (url or "").lower()

    # Exclude obvious non-job sources
    blacklist = [
        "wikipedia.org",
        "stack overflow",
        "stackoverflow.com",
        "quora.com",
        "medium.com",
        ".pdf",
        "hiring-data",
    ]
    for b in blacklist:
        if b in u or b in t:
            return False

    # Salary/compensation explainer pages are not openings.
    if any(word in t for word in ("salary", "equity", "compensation", "pay range")):
        return False

    # If title starts with question words or contains 'what is' it's likely a definition
    if t.startswith(("what is", "what are", "how to", "why is", "definition of")) or "what is" in t:
        return False

    # Exclude directory/listing pages that are not specific openings.
    # These commonly show up as "Backend Engineer Jobs in India" or Wellfound role pages.
    listing_signals = [
        "jobs in ",
        "page ",
        "role |",
        "remote backend engineer jobs",
        "backend engineer jobs",
    ]
    if any(signal in t for signal in listing_signals):
        if "wellfound.com/role/" in u or "/role/" in u:
            return False

    # Wellfound role pages are search/category pages, not individual openings.
    if "wellfound.com/role/" in u:
        return False

    # Require at least one job indicator (job/jobs/career/apply/hiring) in title or url
    indicators = ["job", "jobs", "career", "careers", "apply", "hiring", "vacancy", "position", "openings"]
    if not any(ind in t or ind in u for ind in indicators):
        # allow if role phrase appears and url contains typical ATS segments
        role_norm = role.lower()
        if role_norm in t and any(x in u for x in ("/careers", "/jobs", "apply", "/openings", "jobs/", "careers")):
            return True
        return False

    return True


async def _fetch_serp_page(
    api_key: str,
    params: dict,
) -> list[dict]:
    """Call SerpAPI for one page of results. Returns raw organic_results list."""
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            response = await client.get(
                SERP_URL,
                params={**params, "api_key": api_key},
            )
            if response.status_code != 200:
                logger.warning("SerpAPI returned %s", response.status_code)
                return []
            data = response.json()
            return data.get("organic_results", [])
    except Exception as exc:
        logger.warning("SerpAPI error: %s", exc)
        return []


async def search_serp(
    db: AsyncSession,   # FIX BUG 1: db always passed in, never created here
    role: str,
    category: str,
    location: str,
    size: str,
    experience: str,
) -> list[dict]:
    """
    Search via SerpAPI. Fetches two pages (2 credits).
    For Greenhouse/Lever URLs: calls their APIs directly for real job URLs.
    For all other ATS URLs: uses the Google result URL directly.
    """
    api_key = os.getenv("SERP_API_KEY", "")
    if not api_key:
        logger.warning("SERP_API_KEY not set — skipping SerpAPI search")
        return []

    # Fetch page 1 and page 2 (2 credits total)
    page1_params = build_serp_query(role, category, location, size, page=1)
    page2_params = build_serp_query(role, category, location, size, page=2)

    raw_page1 = await _fetch_serp_page(api_key, page1_params)
    raw_page2 = await _fetch_serp_page(api_key, page2_params)
    raw_items = raw_page1 + raw_page2

    results: list[dict] = []
    seen_combos: set[tuple] = set()

    for item in raw_items:
        url: str = item.get("link", "") or ""
        title: str = item.get("title", "") or ""
        if not url or not title:
            continue

        # Filter obvious non-job pages before extracting company names
        if not _is_likely_job_page(title, url, role):
            continue

        company_name = _extract_company_name(title, url)

        # ── Greenhouse URL found ─────────────────────────────────────────────
        if "boards.greenhouse.io" in url or "greenhouse.io" in url:
            token = extract_identifier(url, "greenhouse.io")
            if token:
                await auto_add_company(
                    db=db,           # FIX BUG 1: passing db explicitly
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
            continue  # Don't use the raw Google URL

        # ── Lever URL found ──────────────────────────────────────────────────
        if "lever.co" in url:
            slug = extract_identifier(url, "lever.co")
            if slug:
                await auto_add_company(
                    db=db,           # FIX BUG 1: passing db explicitly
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
            continue  # Don't use the raw Google URL

        # ── Other ATS URL — use directly ─────────────────────────────────────
        combo = (company_name.lower(), title.lower())
        if combo not in seen_combos:
            seen_combos.add(combo)
            results.append({
                "company_name": company_name,
                "job_title": title,
                "location": location if location != "any" else "",
                "career_url": url,
                "source": "serp",
            })

    logger.info("SerpAPI returned %d results", len(results))
    return results
