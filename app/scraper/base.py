"""Abstract base class for platform-specific job scrapers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional

from app.scraper.rate_limiter import RateLimiter
from app.scraper.browser import BrowserManager


@dataclass
class ScrapedJob:
    """Normalized job data from any platform."""
    external_id: str
    platform: str
    job_url: str
    title: str
    company_name: str
    company_industry: str = ""
    company_size: str = ""
    company_financing: str = ""
    salary_text: str = ""
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    city: str = ""
    district: str = ""
    address: str = ""
    experience_text: str = ""
    experience_years_min: Optional[int] = None
    education: str = ""
    job_type: str = "全职"
    description: str = ""
    welfare_tags: list[str] = field(default_factory=list)
    requirements: list[str] = field(default_factory=list)
    publisher_name: str = ""
    publisher_title: str = ""
    publish_date: str = ""


class BaseScraper(ABC):
    """Abstract base scraper. Subclasses implement platform-specific logic."""

    PLATFORM_NAME: str = ""
    BASE_DELAY: float = 1.0  # seconds between requests

    def __init__(self, browser: BrowserManager, rate_limiter: RateLimiter):
        self.browser = browser
        self.rate_limiter = rate_limiter

    @abstractmethod
    async def search(
        self, keyword: str, city: str = "", max_pages: int = 3
    ) -> list[ScrapedJob]:
        """Search for jobs and return parsed results."""
        ...

    def to_dict(self, job: ScrapedJob) -> dict:
        """Convert ScrapedJob to dict for DB insertion."""
        return {
            "external_id": job.external_id,
            "platform": job.platform,
            "job_url": job.job_url,
            "title": job.title,
            "company_name": job.company_name,
            "company_industry": job.company_industry,
            "company_size": job.company_size,
            "company_financing": job.company_financing,
            "salary_text": job.salary_text,
            "salary_min": job.salary_min,
            "salary_max": job.salary_max,
            "city": job.city,
            "district": job.district,
            "address": job.address,
            "experience_text": job.experience_text,
            "experience_years_min": job.experience_years_min,
            "education": job.education,
            "job_type": job.job_type,
            "description": job.description,
            "welfare_tags": job.welfare_tags,
            "requirements": job.requirements,
            "publisher_name": job.publisher_name,
            "publisher_title": job.publisher_title,
            "publish_date": job.publish_date,
        }
