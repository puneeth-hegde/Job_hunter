"""
query_builder.py
----------------
Builds targeted search queries for SerpAPI and Apify.

SerpAPI targets ATS job board platforms (Greenhouse, Lever, Ashby, etc.)
Apify targets large enterprise career pages that use custom domains.

NOTE on SerpAPI result counts:
Google increasingly limits results to ~10 per page even with num=100.
We request num=10 honestly and paginate to page 2 for a second batch.
Two SerpAPI calls per search = 2 of your 100 monthly credits.
"""

# ── ATS platforms targeted by SerpAPI ────────────────────────────────────────
# These are the job board platforms where startups and mid-size companies post.
ATS_DOMAINS_SERP = [
    "site:lever.co",
    "site:boards.greenhouse.io",
    "site:jobs.ashbyhq.com",
    "site:apply.workable.com",
    "site:careers.smartrecruiters.com",
    "site:instahyre.com",
    "site:cutshort.io",
    "site:wellfound.com",
]

# ── Custom career pages targeted by Apify ────────────────────────────────────
# Large enterprises that do NOT use Greenhouse or Lever.
CUSTOM_DOMAINS_APIFY = [
    "site:amazon.jobs",
    "site:careers.google.com",
    "site:microsoft.com/en/careers",
    "site:flipkart.com/careers",
    "site:careers.infosys.com",
    "site:tcs.com/careers",
    "site:wipro.com/careers",
    "site:swiggy.com/careers",
    "site:zomato.com/careers",
    "site:ola.com/careers",
    "site:careers.walmart.com",
]

# ── Size keyword modifiers ────────────────────────────────────────────────────
SIZE_KEYWORDS: dict[str, str] = {
    "startup":    "startup OR \"series a\" OR \"series b\"",
    "midsize":    "\"series b\" OR \"series c\" OR scaleup",
    "enterprise": "enterprise OR MNC",
    "any":        "",
}


def build_serp_query(
    role: str,
    category: str,
    location: str,
    size: str,
    page: int = 1,
) -> dict:
    """
    Build a SerpAPI query dict.
    Uses intitle: operator to ensure the role appears in the page title.
    This eliminates dictionary/wiki pages that mention the word but aren't jobs.
    """
    domains = " OR ".join(ATS_DOMAINS_SERP)
    size_kw = SIZE_KEYWORDS.get(size, "")

    # intitle: forces the role keyword to appear in the page title
    # This is the critical filter that eliminates non-job pages
    parts = [f'intitle:"{role}"']
    parts.append("-site:wellfound.com/role")
    parts.append("-site:wellfound.com/hiring-data")

    if location.lower() != "any":
        # Require at least one job-related term in the title to avoid definitions/guides
        job_indicators = [
            'job', 'jobs', 'career', 'careers', 'apply', 'hiring', 'opening', 'vacancy', 'position'
        ]
        indicator_clause = "(" + " OR ".join([f"intitle:{i}" for i in job_indicators]) + ")"
        parts.append(indicator_clause)
        parts.append(f'"{location}"')

    if category and category != "any":
        parts.append(category)

    if size_kw:
        parts.append(f"({size_kw})")

    parts.append(f"({domains})")

    query = " ".join(parts)

    params = {
        "q": query,
        "num": 10,
        "gl": "in",
        "hl": "en",
        "start": 0 if page == 1 else 10,
    }
    return params


def build_apify_query(
    role: str,
    category: str,
    location: str,
    size: str,
) -> str:
    """
    Build the search query string for Apify.
    Uses intitle: to ensure results are actual job pages.
    """
    domains = " OR ".join(CUSTOM_DOMAINS_APIFY)
    size_kw = SIZE_KEYWORDS.get(size, "")

    parts = [f'intitle:"{role}"']
    parts.append("-site:wellfound.com/role")
    parts.append("-site:wellfound.com/hiring-data")

    if location.lower() != "any":
        parts.append(f'"{location}"')

    if category and category != "any":
        parts.append(category)

    if size_kw:
        parts.append(f"({size_kw})")

    parts.append(f"({domains})")

    return " ".join(parts)