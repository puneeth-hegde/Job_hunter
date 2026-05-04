"""
company_registry.py
-------------------
FIX BUG 1: Every function takes an explicit AsyncSession parameter.
           No function ever creates its own session — the caller always provides one.
           This prevents the missing-db-arg crash that killed serp_service + apify_service.

FIX BUG 2: Background tasks that call auto_add_company must pass a session
           created via get_background_db(), not the request-scoped session.

FIX BUG 11: extract_identifier is protected against non-token path segments.
"""

import json
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import CompanyRegistry

logger = logging.getLogger(__name__)

# Path segments that look like company slugs but are actually URL structure
# Used to guard against extract_identifier returning junk
_INVALID_IDENTIFIERS = {
    "embed", "v1", "v0", "boards", "jobs", "api", "apply",
    "careers", "job_board", "index", "search", "postings",
}


async def get_companies_by_filter(
    db: AsyncSession,
    ats: str,
    category: str = "any",
    size: str = "any",
) -> list[dict]:
    """
    Return all verified companies for a given ATS platform.
    Optionally filter by size. Returns plain dicts for easy serialization.
    """
    stmt = select(CompanyRegistry).where(
        CompanyRegistry.ats == ats,
        CompanyRegistry.verified == 1,
    )

    if size != "any":
        stmt = stmt.where(
            CompanyRegistry.size.in_([size, "unknown"])
        )

    result = await db.execute(stmt)
    companies = result.scalars().all()

    if category != "any":
        filtered_companies = []
        for company in companies:
            try:
                company_categories = json.loads(company.categories or "[]")
            except json.JSONDecodeError:
                company_categories = []

            if category in company_categories:
                filtered_companies.append(company)
        companies = filtered_companies

    return [
        {
            "id": c.id,
            "name": c.name,
            "ats": c.ats,
            "token": c.token,
            "slug": c.slug,
            "size": c.size,
        }
        for c in companies
    ]


async def auto_add_company(
    db: AsyncSession,           # FIX BUG 1: db is always first, always required
    name: str,
    ats: str,
    token: str | None = None,
    slug: str | None = None,
) -> None:
    """
    Auto-register a company discovered via SerpAPI or Apify.
    Sets verified=0 so it won't pollute the fast registry path
    until manually verified.
    Silently skips if company already exists (UNIQUE constraint).
    """
    if not name or name == "Unknown Company":
        return

    # Check for existing entry to avoid duplicate key error
    if ats == "greenhouse" and token:
        stmt = select(CompanyRegistry).where(
            CompanyRegistry.ats == "greenhouse",
            CompanyRegistry.token == token,
        )
    elif ats == "lever" and slug:
        stmt = select(CompanyRegistry).where(
            CompanyRegistry.ats == "lever",
            CompanyRegistry.slug == slug,
        )
    else:
        return

    existing = await db.execute(stmt)
    if existing.scalar_one_or_none():
        return  # Already exists, skip

    new_company = CompanyRegistry(
        name=name,
        ats=ats,
        token=token,
        slug=slug,
        categories="[]",
        locations="[]",
        size="unknown",
        verified=0,   # Discovered, not verified — won't appear in fast path
        added_at=datetime.now(timezone.utc).isoformat(),
    )
    db.add(new_company)
    # Caller is responsible for commit — we don't commit here
    logger.debug("Auto-registered company: %s (%s)", name, ats)


def extract_identifier(url: str, domain: str) -> str:
    """
    Extract a company token/slug from an ATS URL.

    FIX BUG 11: Guards against returning URL structural segments
    that look like slugs but are not company identifiers.

    Examples:
        https://boards.greenhouse.io/razorpay         → "razorpay"
        https://boards.greenhouse.io/embed/job_board  → "" (blocked)
        https://lever.co/stripe                       → "stripe"
        https://lever.co/v1/                          → "" (blocked)
    """
    try:
        # Split on domain + "/" to get everything after
        after = url.split(domain + "/")
        if len(after) < 2:
            return ""
        # Take the first path segment only
        identifier = after[1].split("/")[0].split("?")[0].strip()

        # Must be non-empty, non-trivial, and not a known structural segment
        if (
            not identifier
            or len(identifier) < 2
            or identifier.lower() in _INVALID_IDENTIFIERS
        ):
            return ""

        return identifier
    except Exception:
        return ""
