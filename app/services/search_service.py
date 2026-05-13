"""Search service — translates function call parameters into SQL queries."""

from typing import Optional
from app.services import job_service


async def search_jobs_tool(params: dict) -> dict:
    """Execute a search_jobs function call and return results.

    This is called by the Claude tool use framework.
    """
    keyword = params.get("keyword", "")
    city = params.get("city", "")
    district = params.get("district", "")
    salary_min = params.get("salary_min")
    salary_max = params.get("salary_max")
    experience_years_max = params.get("experience_years_max")
    education = params.get("education", "")
    platforms = params.get("platforms")
    limit = min(params.get("limit", 15), 30)

    items, total = await job_service.search_jobs(
        keyword=keyword,
        city=city,
        district=district,
        salary_min=salary_min,
        salary_max=salary_max,
        experience_years_max=experience_years_max,
        education=education,
        platforms=platforms,
        page=1,
        per_page=limit,
    )

    return {
        "total": total,
        "items": [
            {
                "id": j.id,
                "title": j.title,
                "company_name": j.company_name,
                "salary_text": j.salary_text,
                "salary_min": j.salary_min,
                "salary_max": j.salary_max,
                "city": j.city,
                "district": j.district,
                "experience_text": j.experience_text,
                "education": j.education,
                "welfare_tags": j.welfare_tags,
                "platform": j.platform,
                "publish_date": j.publish_date,
                "job_url": j.job_url,
            }
            for j in items
        ],
    }
