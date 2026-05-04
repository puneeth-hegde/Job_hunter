"""
schemas.py
----------
FIX BUG 6: This file was completely missing from the original blueprint.
All Pydantic v2 request/response schemas for every endpoint.
"""

from pydantic import BaseModel, HttpUrl, field_validator
from typing import Optional
from enum import Enum


# ── Enums ────────────────────────────────────────────────────────────────────

class CategoryEnum(str, Enum):
    fintech = "fintech"
    edtech = "edtech"
    saas = "saas"
    ecommerce = "ecommerce"
    foodtech = "foodtech"
    healthtech = "healthtech"
    devtools = "devtools"
    any = "any"


class LocationEnum(str, Enum):
    bangalore = "Bangalore"
    mumbai = "Mumbai"
    delhi = "Delhi"
    hyderabad = "Hyderabad"
    chennai = "Chennai"
    remote = "Remote"
    any = "any"


class SizeEnum(str, Enum):
    startup = "startup"
    midsize = "midsize"
    enterprise = "enterprise"
    any = "any"


class ExperienceEnum(str, Enum):
    entry = "entry"      # 0-2 years
    mid = "mid"          # 2-5 years
    senior = "senior"    # 5+ years
    any = "any"


# ── Search ───────────────────────────────────────────────────────────────────

class SearchRequest(BaseModel):
    role: str
    category: CategoryEnum = CategoryEnum.any
    location: LocationEnum = LocationEnum.any
    size: SizeEnum = SizeEnum.any
    experience: ExperienceEnum = ExperienceEnum.any

    @field_validator("role")
    @classmethod
    def role_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("role cannot be empty")
        if len(v) > 100:
            raise ValueError("role too long")
        return v


class SearchResponse(BaseModel):
    status: str                      # "started" | "rate_limited"
    fast_results: list["JobResult"]  # Greenhouse + Lever results returned immediately
    message: str


# ── Job Results ──────────────────────────────────────────────────────────────

class JobResult(BaseModel):
    id: int
    company_name: Optional[str] = None
    job_title: Optional[str] = None
    location: Optional[str] = None
    career_url: str       # greenhouse | lever | serp | apify | linkedin | indeed
    is_verified: int = 0                      # 0=pending, 1=live URL, 2=dead URL
    experience_level: Optional[str] = None    # entry | mid | senior
    salary_range: Optional[str] = None        # e.g. "₹10-15L" or "$80-120K"
    is_verified: int = 0               # 0=pending, 1=live URL, 2=dead URL
    found_at: Optional[str] = None
    history: list[dict] = []

    class Config:
        from_attributes = True


class ResultsResponse(BaseModel):
    results: list[JobResult]
    total: int
    sources_complete: dict             # {"greenhouse": True, "lever": True, "serp": False, "apify": False}


# ── Seen Jobs ────────────────────────────────────────────────────────────────

class MarkSeenRequest(BaseModel):
    career_url: str
    company_name: Optional[str] = None
    job_title: Optional[str] = None

    @field_validator("career_url")
    @classmethod
    def url_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("career_url cannot be empty")
        return v


class SeenCountResponse(BaseModel):
    count: int


class DeleteSeenResponse(BaseModel):
    deleted: int
    message: str


# ── Company Registry ─────────────────────────────────────────────────────────

class CompanyOut(BaseModel):
    id: int
    name: str
    ats: str
    token: Optional[str] = None
    slug: Optional[str] = None
    size: str
    verified: int

    class Config:
        from_attributes = True
