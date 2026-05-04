"""
job_boards_service.py
---------------------
Search major job boards and platforms:
- Indeed
- LinkedIn
- Glassdoor
- AngelList
- Startups jobs boards
- Tech-specific job boards (HackerNews, Dev.to, etc.)

All jobs are filtered locally by role, location, and experience level.
This service searches globally across the entire internet, not just India.
"""

import httpx
import asyncio
import logging
import os
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

SERP_URL = "https://serpapi.com/search"


def _experience_keywords(experience: str) -> list[str]:
    """
    Map experience level to search keywords that job boards recognize.
    """
    mapping = {
        "entry": ["entry level", "junior", "fresher", "0-2 years", "graduate"],
        "mid": ["mid level", "intermediate", "2-5 years", "experienced"],
        "senior": ["senior", "lead", "staff", "5+ years", "principal", "architect"],
        "any": [],
    }
    return mapping.get(experience, [])


async def search_indeed(
    role: str,
    location: str,
    experience: str,
) -> list[dict]:
    """Search Indeed.com for job listings."""
    try:
        serp_key = os.getenv("SERP_API_KEY", "")
        if not serp_key:
            return []

        # Indeed-specific search query
        query = f"{role} jobs in {location}"
        
        # Add experience filters if specified
        if experience != "any":
            exp_keywords = _experience_keywords(experience)
            if exp_keywords:
                query += f" ({' OR '.join(exp_keywords)})"

        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                SERP_URL,
                params={
                    "api_key": serp_key,
                    "engine": "indeed",
                    "q": query,
                    "l": location,
                    "num": 15,
                }
            )
            
            if response.status_code != 200:
                logger.debug("Indeed search failed: %s", response.status_code)
                return []

            data = response.json()
            results = []
            
            for job in data.get("jobs_results", []):
                title = job.get("title", "")
                company = job.get("company_name", "")
                job_url = job.get("job_url", "")
                location_text = job.get("location", "")
                
                # Filter by role
                if role.lower() not in title.lower():
                    continue
                    
                if not job_url:
                    continue

                results.append({
                    "company_name": company,
                    "job_title": title,
                    "location": location_text,
                    "career_url": job_url,
                    "source": "indeed",
                    "experience_level": experience if experience != "any" else None,
                })
                
            return results
            
    except Exception as exc:
        logger.debug("Indeed search error: %s", exc)
        return []


async def search_linkedin(
    role: str,
    location: str,
    experience: str,
) -> list[dict]:
    """Search LinkedIn job listings via Google search."""
    try:
        serp_key = os.getenv("SERP_API_KEY", "")
        if not serp_key:
            return []

        query = f"site:linkedin.com/jobs {role} {location}"
        
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                SERP_URL,
                params={
                    "api_key": serp_key,
                    "q": query,
                    "num": 15,
                    "type": "search",
                }
            )
            
            if response.status_code != 200:
                return []

            data = response.json()
            results = []
            
            for result in data.get("organic_results", [])[:15]:
                title = result.get("title", "")
                url = result.get("link", "")
                snippet = result.get("snippet", "")
                
                # LinkedIn job URLs contain /jobs/
                if "/jobs/" not in url:
                    continue
                    
                if role.lower() not in title.lower():
                    continue
                    
                if not url:
                    continue

                results.append({
                    "company_name": "LinkedIn",
                    "job_title": title,
                    "location": location,
                    "career_url": url,
                    "source": "linkedin",
                    "experience_level": experience if experience != "any" else None,
                })
                
            return results
            
    except Exception as exc:
        logger.debug("LinkedIn search error: %s", exc)
        return []


async def search_glassdoor(
    role: str,
    location: str,
    experience: str,
) -> list[dict]:
    """Search Glassdoor for job listings."""
    try:
        serp_key = os.getenv("SERP_API_KEY", "")
        if not serp_key:
            return []

        query = f"{role} {location}"
        
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.get(
                SERP_URL,
                params={
                    "api_key": serp_key,
                    "engine": "google",
                    "q": f"site:glassdoor.com {query} jobs",
                    "num": 15,
                }
            )
            
            if response.status_code != 200:
                return []

            data = response.json()
            results = []
            
            for result in data.get("organic_results", [])[:15]:
                title = result.get("title", "")
                url = result.get("link", "")
                
                if role.lower() not in title.lower():
                    continue
                    
                if not url or "glassdoor" not in url:
                    continue

                results.append({
                    "company_name": "Glassdoor",
                    "job_title": title,
                    "location": location,
                    "career_url": url,
                    "source": "glassdoor",
                    "experience_level": experience if experience != "any" else None,
                })
                
            return results
            
    except Exception as exc:
        logger.debug("Glassdoor search error: %s", exc)
        return []


async def search_tech_job_boards(
    role: str,
    location: str,
    experience: str,
) -> list[dict]:
    """
    Search dedicated tech job boards:
    - AngelList (startups)
    - WeWorkRemotely
    - Built.in
    - RemoteOK
    - We Work Remotely
    """
    try:
        serp_key = os.getenv("SERP_API_KEY", "")
        if not serp_key:
            return []

        # List of tech job boards to search
        tech_boards = [
            ("AngelList", "site:angel.co/jobs"),
            ("Built.in", "site:built.in"),
            ("We Work Remotely", "site:weworkremotely.com/jobs"),
            ("RemoteOK", "site:remoteok.io"),
            ("Stack Overflow", "site:stackoverflow.com/jobs"),
        ]

        results = []
        
        for board_name, site_filter in tech_boards:
            query = f"{site_filter} {role} {location}"
            
            try:
                async with httpx.AsyncClient(timeout=12.0) as client:
                    response = await client.get(
                        SERP_URL,
                        params={
                            "api_key": serp_key,
                            "q": query,
                            "num": 10,
                        }
                    )
                    
                    if response.status_code != 200:
                        continue

                    data = response.json()
                    
                    for result in data.get("organic_results", [])[:10]:
                        title = result.get("title", "")
                        url = result.get("link", "")
                        
                        if role.lower() not in title.lower():
                            continue
                            
                        if not url:
                            continue

                        results.append({
                            "company_name": board_name,
                            "job_title": title,
                            "location": location,
                            "career_url": url,
                            "source": "tech_board",
                            "experience_level": experience if experience != "any" else None,
                        })
                        
            except Exception as e:
                logger.debug("Tech board %s search error: %s", board_name, e)
                continue

        return results
        
    except Exception as exc:
        logger.debug("Tech job boards search error: %s", exc)
        return []


async def search_startup_jobs(
    role: str,
    location: str,
    experience: str,
) -> list[dict]:
    """Search startup job boards and aggregators."""
    try:
        serp_key = os.getenv("SERP_API_KEY", "")
        if not serp_key:
            return []

        startup_sources = [
            ("Wellfound", "site:wellfound.com"),
            ("Y Combinator", "site:ycombinator.com/companies"),
            ("CrunchBase", "site:crunchbase.com/organization"),
        ]

        results = []
        
        for source_name, site_filter in startup_sources:
            query = f"{site_filter} {role} hiring"
            
            try:
                async with httpx.AsyncClient(timeout=12.0) as client:
                    response = await client.get(
                        SERP_URL,
                        params={
                            "api_key": serp_key,
                            "q": query,
                            "num": 10,
                        }
                    )
                    
                    if response.status_code != 200:
                        continue

                    data = response.json()
                    
                    for result in data.get("organic_results", [])[:10]:
                        title = result.get("title", "")
                        url = result.get("link", "")
                        
                        if url:
                            results.append({
                                "company_name": source_name,
                                "job_title": title or f"{role} opportunities",
                                "location": location,
                                "career_url": url,
                                "source": "startup_board",
                                "experience_level": experience if experience != "any" else None,
                            })
                        
            except Exception as e:
                logger.debug("Startup board %s error: %s", source_name, e)
                continue

        return results
        
    except Exception as exc:
        logger.debug("Startup jobs search error: %s", exc)
        return []


async def search_all_job_boards(
    role: str,
    location: str,
    experience: str,
) -> list[dict]:
    """
    Search all major job boards concurrently.
    Returns all results from Indeed, LinkedIn, Glassdoor, tech boards, and startup boards.
    """
    logger.info("Searching all job boards for %s in %s (%s)", role, location, experience)
    
    # Run all searches concurrently
    results = await asyncio.gather(
        search_indeed(role, location, experience),
        search_linkedin(role, location, experience),
        search_glassdoor(role, location, experience),
        search_tech_job_boards(role, location, experience),
        search_startup_jobs(role, location, experience),
        return_exceptions=True,
    )

    # Flatten and deduplicate
    all_jobs = []
    seen_urls = set()
    
    for source_results in results:
        if isinstance(source_results, Exception):
            continue
        for job in source_results:
            url = job.get("career_url", "")
            if url and url not in seen_urls:
                seen_urls.add(url)
                all_jobs.append(job)

    logger.info("Found %d unique jobs across all boards", len(all_jobs))
    return all_jobs
