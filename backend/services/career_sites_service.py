"""
career_sites_service.py
-----------------------
Search direct company career websites for job openings.
This service searches the entire internet for company career pages,
prioritizing FAANG, Indian startups, and tech companies.

Searches both known companies and discovers new ones dynamically.
"""

import httpx
import asyncio
import logging
import os

logger = logging.getLogger(__name__)

SERP_URL = "https://serpapi.com/search"


def _extract_company_from_career_url(url: str) -> str:
    """
    Extract company name from a career URL.
    Examples:
    - careers.google.com -> Google
    - jobs.amazon.com -> Amazon
    - example.com/careers -> example
    """
    try:
        # Extract domain
        parts = url.split("/")[2].split(".")
        
        if parts[0] in ("careers", "jobs", "hiring", "work", "apply"):
            return parts[1].title() if len(parts) > 1 else "Unknown"
        else:
            return parts[0].title()
    except:
        return "Unknown Company"


async def search_tech_company_careers(
    role: str,
    location: str,
    experience: str,
) -> list[dict]:
    """
    Search for job openings on tech company career pages.
    Covers major tech companies, FAANG, and unicorns.
    """
    try:
        serp_key = os.getenv("SERP_API_KEY", "")
        if not serp_key:
            return []

        # Search patterns for finding career pages
        query = f"careers {role} {location} hiring site:careers.* OR site:jobs.* OR site:*/careers/jobs"
        
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                SERP_URL,
                params={
                    "api_key": serp_key,
                    "q": query,
                    "num": 20,
                }
            )
            
            if response.status_code != 200:
                logger.debug("Tech company careers search failed: %s", response.status_code)
                return []

            data = response.json()
            results = []
            
            for result in data.get("organic_results", [])[:20]:
                title = result.get("title", "")
                url = result.get("link", "")
                
                # Filter for career pages
                if any(x in url.lower() for x in ["/careers", "/jobs", "careers.", "jobs."]):
                    if role.lower() in title.lower() or "career" in title.lower():
                        if url:
                            company_name = _extract_company_from_career_url(url)
                            results.append({
                                "company_name": company_name,
                                "job_title": title,
                                "location": location,
                                "career_url": url,
                                "source": "career_site",
                                "experience_level": experience if experience != "any" else None,
                            })
                
            return results
            
    except Exception as exc:
        logger.debug("Tech company careers search error: %s", exc)
        return []


async def search_startup_career_sites(
    role: str,
    location: str,
    experience: str,
) -> list[dict]:
    """
    Search for jobs at Indian and global startups.
    Looks for career pages with common startup patterns.
    """
    try:
        serp_key = os.getenv("SERP_API_KEY", "")
        if not serp_key:
            return []

        # Search for startup career pages
        query = f"startup {role} {location} we're hiring apply now"
        
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                SERP_URL,
                params={
                    "api_key": serp_key,
                    "q": query,
                    "num": 20,
                }
            )
            
            if response.status_code != 200:
                return []

            data = response.json()
            results = []
            
            for result in data.get("organic_results", [])[:20]:
                title = result.get("title", "")
                url = result.get("link", "")
                snippet = result.get("snippet", "")
                
                # Filter for job postings
                if any(x in snippet.lower() or x in title.lower() for x in ["hiring", "apply", "join", "openings"]):
                    if role.lower() in title.lower() or role.lower() in snippet.lower():
                        if url and "/careers" in url or "/jobs" in url or "/hiring" in url:
                            company_name = _extract_company_from_career_url(url)
                            results.append({
                                "company_name": company_name,
                                "job_title": title,
                                "location": location,
                                "career_url": url,
                                "source": "startup_career",
                                "experience_level": experience if experience != "any" else None,
                            })
                
            return results
            
    except Exception as exc:
        logger.debug("Startup career sites search error: %s", exc)
        return []


async def search_geographic_career_pages(
    role: str,
    location: str,
    experience: str,
) -> list[dict]:
    """
    Search for career pages specific to a geographic location.
    Targets local companies hiring in specific cities/regions.
    """
    try:
        serp_key = os.getenv("SERP_API_KEY", "")
        if not serp_key:
            return []

        # Location-specific search
        query = f"{role} jobs {location} career page company hiring"
        
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                SERP_URL,
                params={
                    "api_key": serp_key,
                    "q": query,
                    "num": 20,
                }
            )
            
            if response.status_code != 200:
                return []

            data = response.json()
            results = []
            seen_domains = set()
            
            for result in data.get("organic_results", [])[:20]:
                title = result.get("title", "")
                url = result.get("link", "")
                
                if not url:
                    continue
                
                # Extract domain to avoid duplicates
                domain = url.split("/")[2]
                if domain in seen_domains:
                    continue
                    
                if role.lower() in title.lower():
                    seen_domains.add(domain)
                    company_name = _extract_company_from_career_url(url)
                    results.append({
                        "company_name": company_name,
                        "job_title": title,
                        "location": location,
                        "career_url": url,
                        "source": "location_career",
                        "experience_level": experience if experience != "any" else None,
                    })
                
            return results
            
    except Exception as exc:
        logger.debug("Geographic career pages search error: %s", exc)
        return []


async def search_all_career_sites(
    role: str,
    location: str,
    experience: str,
) -> list[dict]:
    """
    Search all types of career sites:
    - Tech company career pages
    - Startup career sites
    - Location-specific career pages

    Returns deduplicated list of career page jobs.
    """
    logger.info("Searching career sites for %s in %s", role, location)
    
    # Run all searches concurrently
    results = await asyncio.gather(
        search_tech_company_careers(role, location, experience),
        search_startup_career_sites(role, location, experience),
        search_geographic_career_pages(role, location, experience),
        return_exceptions=True,
    )

    # Flatten and deduplicate
    all_jobs = []
    seen_urls = set()
    
    for source_results in results:
        if isinstance(source_results, Exception):
            logger.warning("Career site search error: %s", source_results)
            continue
        for job in source_results:
            url = job.get("career_url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_jobs.append(job)

    logger.info("Found %d unique career site jobs", len(all_jobs))
    return all_jobs
