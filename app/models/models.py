"""Pydantic models for API serialization."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ── Company ───────────────────────────────────────────────────────────────

class CompanyBase(BaseModel):
    name: str
    industry: str = ""
    size: str = ""
    financing_stage: str = ""


# ── Job ───────────────────────────────────────────────────────────────────

class JobSearchParams(BaseModel):
    keyword: Optional[str] = None
    city: Optional[str] = None
    district: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    experience_years_max: Optional[int] = None
    education: Optional[str] = None
    platform: Optional[str] = None
    platforms: Optional[list[str]] = None
    page: int = Field(default=1, ge=1)
    per_page: int = Field(default=20, ge=1, le=100)


class JobSummary(BaseModel):
    id: int
    title: str
    company_name: str
    company_industry: str = ""
    company_size: str = ""
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    salary_text: str = ""
    city: str = ""
    district: str = ""
    experience_text: str = ""
    education: str = ""
    welfare_tags: list[str] = []
    platform: str = ""
    publish_date: str = ""
    job_url: str = ""
    job_type: str = "全职"


class JobDetail(JobSummary):
    description: str = ""
    address: str = ""
    requirements: list[str] = []
    publisher_name: str = ""
    publisher_title: str = ""
    first_seen_at: Optional[str] = None
    last_seen_at: Optional[str] = None


class SearchResponse(BaseModel):
    total: int
    page: int
    per_page: int
    items: list[JobSummary]


class JobStats(BaseModel):
    total_jobs: int
    by_platform: dict[str, int]
    by_city: dict[str, int]


# ── Chat ──────────────────────────────────────────────────────────────────

class ConversationCreate(BaseModel):
    pass


class ConversationSummary(BaseModel):
    id: int
    title: str
    message_count: int = 0
    updated_at: Optional[str] = None


class ChatMessageOut(BaseModel):
    id: int
    role: str
    content: str
    metadata: str = "{}"
    created_at: Optional[str] = None


class ChatMessageIn(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)


# ── Scrape ────────────────────────────────────────────────────────────────

class ScrapeRequest(BaseModel):
    platform: str = "51job"
    keyword: str = "直播"
    city: str = ""
    max_pages: int = 3


class ScrapeRunSummary(BaseModel):
    id: int
    platform: str
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    status: str
    jobs_found: int = 0
    jobs_inserted: int = 0
    error_message: str = ""


# ── Favorites ──────────────────────────────────────────────────────────────

class FavoriteCreate(BaseModel):
    job_id: int
    rating: int = 0
    notes: str = ""


class FavoriteUpdate(BaseModel):
    rating: int = 0
    notes: str = ""


class FavoriteOut(BaseModel):
    id: int
    job_id: int
    username: str
    rating: int
    notes: str
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    # Joined fields from jobs table
    job_title: str = ""
    company_name: str = ""
    salary_text: str = ""
    city: str = ""
    district: str = ""
    platform: str = ""
    job_url: str = ""
