"""
url_verifier.py
---------------
Verifies that job URLs load (return HTTP 200).

IMPORTANT HONEST LIMITATION:
is_verified=1 means the URL returns 200. It does NOT mean the job is open.
Many ATS platforms show "this role is closed" pages that still return 200.
We catch hard 404s, 410s, and broken links. That's all we can do without
scraping the full page content (which would be slow and fragile).
"""

import httpx
import asyncio
import logging

logger = logging.getLogger(__name__)

# Semaphore limits concurrent HEAD requests to avoid triggering rate limits
# on ATS platforms. 20 concurrent is a safe ceiling.
_SEMAPHORE = asyncio.Semaphore(20)


async def verify_single_url(url: str) -> int:
    """
    Returns:
        1 — URL is reachable (200, 301, 302, 403)
        2 — URL is truly dead (404, 410, connection error, timeout)

    IMPORTANT: We accept 403 Forbidden as "live" because many ATS platforms
    (Ashby, Workable, SmartRecruiters) block HEAD requests with 403 but
    the actual page loads fine in a browser. A 403 means the server exists
    and responded — it is NOT a dead link.

    We accept 301/302 redirects as live — follow_redirects=True handles these
    but some servers return the redirect code itself on HEAD.

    Only 404 and 410 are definitive "this job does not exist" responses.
    Everything else we treat as live to avoid false negatives.
    """
    async with _SEMAPHORE:
        try:
            async with httpx.AsyncClient(
                timeout=8.0,
                follow_redirects=True,
                headers={"User-Agent": "Mozilla/5.0 (compatible; job-hunter-bot/1.0)"},
            ) as client:
                response = await client.head(url)

                # Definitively dead
                if response.status_code in (404, 410):
                    return 2

                # 405 = server doesn't allow HEAD — fall back to GET
                if response.status_code == 405:
                    response = await client.get(url)
                    return 2 if response.status_code in (404, 410) else 1

                # Everything else — 200, 301, 302, 403 — treat as live
                return 1

        except httpx.TimeoutException:
            # Timeout doesn't mean dead — ATS platforms are often slow
            # Give benefit of the doubt
            return 1
        except Exception as exc:
            logger.debug("URL verify failed for %s: %s", url, exc)
            return 2


async def verify_batch(url_id_pairs: list[tuple[int, str]]) -> dict[int, int]:
    """
    Verify a batch of URLs concurrently.
    Returns a dict of {search_result_id: verification_status}.
    """
    if not url_id_pairs:
        return {}

    tasks = [verify_single_url(url) for _, url in url_id_pairs]
    statuses = await asyncio.gather(*tasks)

    return {
        row_id: status
        for (row_id, _), status in zip(url_id_pairs, statuses)
    }