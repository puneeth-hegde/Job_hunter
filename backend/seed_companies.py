"""
seed_companies.py
-----------------
FIX BUG 10: The original blueprint provided no seed data.
Without this file the company registry is empty and the fast path
(Greenhouse + Lever results in 2–5 seconds) returns zero results.

Run this ONCE after first setup:
    cd backend
    python -m seed_companies

This script verifies each token/slug is live before inserting.
Companies that return a non-200 response are inserted as verified=0
and will not appear in fast search results until manually confirmed.

HOW TO VERIFY A GREENHOUSE TOKEN:
    Visit: https://boards.greenhouse.io/{token}
    If you see a jobs page, the token is correct.

HOW TO VERIFY A LEVER SLUG:
    Visit: https://jobs.lever.co/{slug}
    If you see a jobs listing, the slug is correct.

HOW TO ADD MORE COMPANIES:
    1. Find a company's career page URL
    2. If it contains boards.greenhouse.io/{token} — add to GREENHOUSE_COMPANIES
    3. If it contains jobs.lever.co/{slug} — add to LEVER_COMPANIES
    4. Re-run this script
"""

import asyncio
import httpx
import sys
import os

# Allow running from the backend directory
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.database import AsyncSessionLocal, init_db
from backend.models import CompanyRegistry
from sqlalchemy import select
from datetime import datetime, timezone

# ─────────────────────────────────────────────────────────────────────────────
# GREENHOUSE COMPANIES (Extended list - Indian tech + Global tech)
# Format: (display_name, board_token, size, categories_json, locations_json)
# ─────────────────────────────────────────────────────────────────────────────
GREENHOUSE_COMPANIES = [
    # Global Tech Giants
    ("Google",          "google",          "enterprise", '["devtools","saas"]','["Bangalore","Remote"]'),
    ("Microsoft",       "microsoftcareers","enterprise", '["devtools","saas"]','["Bangalore","Remote"]'),
    ("Amazon",          "amazon",          "enterprise", '["saas","ecommerce"]','["Bangalore","Remote"]'),
    ("Apple",           "apple",           "enterprise", '["devtools"]',      '["Bangalore","Remote"]'),
    ("Meta",            "facebook",        "enterprise", '["saas","devtools"]','["Bangalore","Remote"]'),
    ("Netflix",         "netflix",         "enterprise", '["saas"]',          '["Bangalore","Remote"]'),
    
    # Payments & Fintech
    ("Razorpay",        "razorpay",        "midsize",    '["fintech"]',      '["Bangalore"]'),
    ("CRED",            "cred",            "midsize",    '["fintech"]',      '["Bangalore"]'),
    ("Stripe",          "stripe",          "enterprise", '["fintech"]',        '["Bangalore","Remote"]'),
    ("PayPal",          "paypal",          "enterprise", '["fintech"]',       '["Bangalore","Remote"]'),
    ("Square",          "squareup",        "enterprise", '["fintech"]',       '["Bangalore","Remote"]'),
    ("Wise",            "wise",            "enterprise", '["fintech"]',       '["Bangalore","Remote"]'),
    
    # DevTools
    ("BrowserStack",    "browserstack",    "midsize",    '["devtools"]',     '["Mumbai","Remote"]'),
    ("Postman",         "postman",         "midsize",    '["devtools"]',     '["Bangalore","Remote"]'),
    ("GitHub",          "github",          "enterprise", '["devtools"]',     '["Bangalore","Remote"]'),
    ("GitLab",          "gitlab",          "enterprise", '["devtools"]',     '["Remote"]'),
    ("HashiCorp",       "hashicorp",       "enterprise", '["devtools"]',     '["Remote"]'),
    ("Docker",          "docker",          "enterprise", '["devtools"]',     '["Remote"]'),
    ("Databricks",      "databricks",      "enterprise", '["devtools"]',     '["Bangalore","Remote"]'),
    
    # SaaS & Enterprise
    ("Chargebee",       "chargebee",       "midsize",    '["saas","fintech"]','["Chennai","Remote"]'),
    ("Freshworks",      "freshworks",      "enterprise", '["saas"]',          '["Chennai","Hyderabad"]'),
    ("Zendesk",         "zendesk",         "enterprise", '["saas"]',          '["Hyderabad","Bangalore"]'),
    ("Atlassian",       "atlassian",       "enterprise", '["devtools","saas"]','["Bangalore","Remote"]'),
    ("Twilio",          "twilio",          "enterprise", '["saas","devtools"]','["Bangalore","Remote"]'),
    ("HubSpot",         "hubspot",         "enterprise", '["saas"]',           '["Remote"]'),
    ("Slack",           "slackhq",         "enterprise", '["saas"]',           '["Bangalore","Remote"]'),
    ("Cloudflare",      "cloudflare",      "enterprise", '["devtools","saas"]','["Bangalore","Remote"]'),
    
    # Infrastructure & Cloud
    ("Rubrik",          "rubrik",          "enterprise", '["saas","devtools"]','["Bangalore"]'),
    ("Coherence",       "coherence",       "startup",    '["devtools"]',     '["Remote"]'),
    ("Supabase",        "supabase",        "startup",    '["devtools","saas"]','["Remote"]'),
    ("Vercel",          "vercel",          "startup",    '["devtools"]',     '["Remote"]'),
    ("Cloudinary",      "cloudinary",      "enterprise", '["saas","devtools"]','["Bangalore","Remote"]'),
    
    # Logistics & Delivery
    ("Swiggy",          "swiggy",          "enterprise", '["foodtech"]',      '["Bangalore","Mumbai"]'),
    ("Flipkart",        "flipkart",        "enterprise", '["ecommerce"]',     '["Bangalore","Mumbai"]'),
    ("Ola",             "ola",             "enterprise", '["saas"]',           '["Bangalore"]'),
    ("Delhivery",       "delhivery",       "enterprise", '["ecommerce"]',     '["Delhi","Bangalore"]'),
    
    # EdTech
    ("Unacademy",       "unacademy",       "midsize",    '["edtech"]',         '["Bangalore"]'),
    ("Byju\'s",         "byjus",           "enterprise", '["edtech"]',        '["Bangalore"]'),
    ("Vedantu",         "vedantu",         "midsize",    '["edtech"]',        '["Bangalore"]'),
    ("upGrad",          "upgrad",          "midsize",    '["edtech"]',         '["Mumbai","Bangalore"]'),
    
    # Healthcare
    ("Apollo",          "apollohospitals", "enterprise", '["healthtech"]',    '["Hyderabad","Bangalore"]'),
    ("Practo",          "practo",          "midsize",    '["healthtech"]',     '["Bangalore"]'),
    
    # InsurTech & FinServices
    ("Policybazaar",    "policybazaar",    "enterprise", '["fintech"]',       '["Delhi","Bangalore"]'),
    
    # Other SaaSStartups
    ("Khatabook",       "khatabook",       "startup",    '["fintech","saas"]', '["Bangalore"]'),
    ("Groww",           "groww",           "midsize",    '["fintech"]',        '["Bangalore"]'),
    ("Innovaccer",      "innovaccer",      "midsize",    '["healthtech","saas"]','["Delhi","Remote"]'),
    ("Keka",            "keka",            "midsize",    '["saas"]',           '["Hyderabad","Remote"]'),
    ("Yellow.ai",       "yellowmessenger", "midsize",    '["saas"]',           '["Bangalore","Remote"]'),
    ("MoEngage",        "moengage",        "midsize",    '["saas"]',           '["Bangalore","Remote"]'),
    ("Darwinbox",       "darwinbox",       "midsize",    '["saas"]',           '["Hyderabad","Bangalore"]'),
    ("Vymo",            "vymo",            "startup",    '["saas","fintech"]', '["Bangalore"]'),
    ("Wingify",         "wingify",         "midsize",    '["saas","devtools"]','["Delhi","Remote"]'),
    ("HashedIn",        "hashedin",        "midsize",    '["devtools","saas"]','["Bangalore"]'),
    ("Sansan",          "sansan",          "midsize",    '["saas"]',           '["Bangalore"]'),
    ("Sprinklr",        "sprinklr",        "enterprise", '["saas"]',           '["Hyderabad","Bangalore"]'),
    ("Druva",           "druva",           "midsize",    '["saas","devtools"]','["Pune","Remote"]'),
    ("Urban Company",   "urbancompany",    "midsize",    '["saas"]',           '["Bangalore","Gurgaon"]'),
    ("Lenskart",        "lenskart",        "midsize",    '["ecommerce"]',      '["Delhi","Bangalore"]'),
    ("Clevertap",       "clevertap",       "midsize",    '["saas"]',           '["Mumbai","Bangalore"]'),
]

# ─────────────────────────────────────────────────────────────────────────────
# LEVER COMPANIES
# Format: (display_name, slug, size, categories_json, locations_json)
# ─────────────────────────────────────────────────────────────────────────────
LEVER_COMPANIES = [
    # Fintech / SaaS / Startup heavy
    ("PhonePe",         "phonepe",         "enterprise", '["fintech"]',       '["Bangalore"]'),
    ("Meesho",          "meesho",          "midsize",    '["ecommerce"]',      '["Bangalore"]'),
    ("Zepto",           "zepto",           "startup",    '["foodtech","ecommerce"]','["Mumbai","Bangalore"]'),
    ("Slice",           "sliceit",         "startup",    '["fintech"]',        '["Bangalore"]'),
    ("Setu",            "setu",            "startup",    '["fintech","devtools"]','["Bangalore","Remote"]'),
    ("Recko",           "recko",           "startup",    '["fintech","saas"]', '["Bangalore"]'),
    ("Plum",            "plum",            "startup",    '["fintech","healthtech"]','["Bangalore"]'),
    ("Open Financial",  "open",            "startup",    '["fintech"]',        '["Bangalore"]'),
    ("Jar",             "jar",             "startup",    '["fintech"]',        '["Bangalore"]'),
    ("Jupiter",         "jupiter",         "startup",    '["fintech"]',        '["Bangalore"]'),
    ("Stanza Living",   "stanzaliving",    "startup",    '["saas"]',           '["Delhi","Bangalore"]'),
    ("Zetwerk",         "zetwerk",         "midsize",    '["saas","ecommerce"]','["Bangalore"]'),
    ("Delhivery",       "delhivery",       "enterprise", '["ecommerce","saas"]','["Delhi","Bangalore"]'),
    ("Ezetap",          "ezetap",          "startup",    '["fintech"]',        '["Bangalore"]'),
    ("Vyapar",          "vyapar",          "startup",    '["saas","fintech"]', '["Bangalore"]'),
    ("Healthify Me",    "healthifyme",     "midsize",    '["healthtech"]',     '["Bangalore","Remote"]'),
    ("Practo",          "practo",          "midsize",    '["healthtech"]',     '["Bangalore"]'),
    ("Cure.fit",        "curefit",         "midsize",    '["healthtech","saas"]','["Bangalore"]'),
    ("Nykaa",           "nykaa",           "enterprise", '["ecommerce"]',      '["Mumbai","Delhi"]'),
    ("Vedantu",         "vedantu",         "midsize",    '["edtech"]',         '["Bangalore"]'),
    ("Simplilearn",     "simplilearn",     "midsize",    '["edtech","saas"]',  '["Bangalore","Remote"]'),
    ("LEAD School",     "lead",            "startup",    '["edtech"]',         '["Mumbai","Bangalore"]'),
    ("Mindtickle",      "mindtickle",      "midsize",    '["saas"]',           '["Pune","Remote"]'),
    ("Icertis",         "icertis",         "enterprise", '["saas"]',           '["Pune","Hyderabad"]'),
    ("Exotel",          "exotel",          "midsize",    '["saas","devtools"]','["Bangalore","Remote"]'),
    ("Signzy",          "signzy",          "startup",    '["fintech","saas"]', '["Bangalore"]'),
    ("Decentro",        "decentro",        "startup",    '["fintech","devtools"]','["Bangalore","Remote"]'),
    ("Zeta",            "zeta-tech",       "midsize",    '["fintech","saas"]', '["Bangalore"]'),
    ("Cashfree",        "cashfreepaymentsind","midsize", '["fintech"]',        '["Bangalore"]'),
    ("BharatPe",        "bharatpe",        "midsize",    '["fintech"]',        '["Delhi","Bangalore"]'),
    
    # Global Tech Unicorns
    ("Figma",           "figma",           "enterprise", '["devtools","saas"]','["Remote"]'),
    ("Notion",          "notion",          "enterprise", '["saas"]',          '["Remote"]'),
    ("Canva",           "canva",           "enterprise", '["saas","devtools"]','["Remote"]'),
    ("Shopify",         "shopify",         "enterprise", '["saas","ecommerce"]','["Remote"]'),
    ("Airbnb",          "airbnb",          "enterprise", '["saas","ecommerce"]','["Remote"]'),
    ("Uber",            "uber",            "enterprise", '["saas","ecommerce"]','["Bangalore","Remote"]'),
    
    # Additional Indian Startups
    ("Paytm",           "paytm",           "enterprise", '["fintech"]',       '["Bangalore"]'),
    ("Monzo",           "monzo",           "enterprise", '["fintech"]',       '["Remote"]'),
    ("Revolut",         "revolut",         "enterprise", '["fintech"]',       '["Bangalore","Remote"]'),
    ("1mg",             "1mg",             "midsize",    '["healthtech","ecommerce"]','["Delhi","Bangalore"]'),
    ("Curesmith",       "cure-smith",      "startup",    '["healthtech"]',     '["Bangalore"]'),
    ("Toppr",           "toppr",           "startup",    '["edtech"]',         '["Hyderabad"]'),
    ("Flipkart",        "flipkart",        "enterprise", '["ecommerce"]',     '["Bangalore","Mumbai"]'),
    ("Amazon India",    "amazon-india",    "enterprise", '["ecommerce"]',      '["Bangalore","Mumbai"]'),
    ("Swiggy",          "swiggy",          "enterprise", '["foodtech"]',       '["Bangalore","Mumbai"]'),
    ("Dunzo",           "dunzo",           "midsize",    '["ecommerce","foodtech"]','["Bangalore"]'),
    ("Shadowfax",       "shadowfax",       "startup",    '["logistics"]',      '["Hyderabad","Bangalore"]'),
    ("Credible Labs",   "credible",        "startup",    '["fintech"]',        '["Bangalore"]'),
    ("Gupshup",         "gupshup",         "midsize",    '["saas","devtools"]','["Bangalore"]'),
    ("Freshdesk",       "freshdesk",       "enterprise", '["saas"]',           '["Chennai"]'),
    ("Niyo",            "niyo",            "startup",    '["fintech"]',        '["Bangalore"]'),
    ("NoBroker",        "nobroker",        "midsize",    '["saas","ecommerce"]','["Mumbai","Bangalore"]'),
]


async def verify_greenhouse_token(token: str) -> bool:
    url = f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs"
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(url)
            return resp.status_code == 200
    except Exception:
        return False


async def verify_lever_slug(slug: str) -> bool:
    url = f"https://api.lever.co/v0/postings/{slug}?mode=json"
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.get(url)
            return resp.status_code == 200
    except Exception:
        return False


async def seed():
    print("Initializing database...")
    await init_db()
    print("Database ready.\n")

    async with AsyncSessionLocal() as db:
        inserted = 0
        skipped = 0
        failed_verification = 0
        now = datetime.now(timezone.utc).isoformat()

        # ── Seed Greenhouse companies ─────────────────────────────────────────
        print(f"Seeding {len(GREENHOUSE_COMPANIES)} Greenhouse companies...")
        for name, token, size, categories, locations in GREENHOUSE_COMPANIES:
            # Check if already exists
            existing = await db.execute(
                select(CompanyRegistry).where(
                    CompanyRegistry.ats == "greenhouse",
                    CompanyRegistry.token == token,
                )
            )
            if existing.scalar_one_or_none():
                print(f"  SKIP (exists): {name}")
                skipped += 1
                continue

            # Verify token is live
            is_live = await verify_greenhouse_token(token)
            if not is_live:
                print(f"  WARN (unverified): {name} — token '{token}' returned non-200")
                # Still insert, but as verified=0
                failed_verification += 1

            db.add(CompanyRegistry(
                name=name,
                ats="greenhouse",
                token=token,
                slug=None,
                categories=categories,
                locations=locations,
                size=size,
                verified=1 if is_live else 0,
                added_at=now,
            ))
            status = "OK" if is_live else "unverified"
            print(f"  {status}: {name} (token: {token})")
            inserted += 1

        # ── Seed Lever companies ──────────────────────────────────────────────
        print(f"\nSeeding {len(LEVER_COMPANIES)} Lever companies...")
        for name, slug, size, categories, locations in LEVER_COMPANIES:
            existing = await db.execute(
                select(CompanyRegistry).where(
                    CompanyRegistry.ats == "lever",
                    CompanyRegistry.slug == slug,
                )
            )
            if existing.scalar_one_or_none():
                print(f"  SKIP (exists): {name}")
                skipped += 1
                continue

            is_live = await verify_lever_slug(slug)
            if not is_live:
                print(f"  WARN (unverified): {name} — slug '{slug}' returned non-200")
                failed_verification += 1

            db.add(CompanyRegistry(
                name=name,
                ats="lever",
                token=None,
                slug=slug,
                categories=categories,
                locations=locations,
                size=size,
                verified=1 if is_live else 0,
                added_at=now,
            ))
            status = "OK" if is_live else "unverified"
            print(f"  {status}: {name} (slug: {slug})")
            inserted += 1

        await db.commit()

    print(f"\n{'='*50}")
    print(f"Seed complete.")
    print(f"  Inserted:            {inserted}")
    print(f"  Skipped (existed):   {skipped}")
    print(f"  Failed verification: {failed_verification} (inserted as verified=0)")
    print(f"\nCompanies with verified=0 will NOT appear in fast search results.")
    print(f"To manually verify a company, run:")
    print(f"  python -m backend.manage verify <company_name>")


if __name__ == "__main__":
    asyncio.run(seed())
