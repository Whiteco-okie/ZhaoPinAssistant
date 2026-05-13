"""Job listing and search API endpoints."""

from fastapi import APIRouter, HTTPException, Query

from app.models.models import (
    JobDetail,
    JobSearchParams,
    JobStats,
    SearchResponse,
    JobSummary,
)
from app.services import job_service

router = APIRouter(tags=["jobs"])


@router.get("/jobs", response_model=SearchResponse)
async def list_jobs(
    keyword: str = Query("", description="搜索关键词"),
    city: str = Query("", description="城市"),
    district: str = Query("", description="区/县"),
    salary_min: int = Query(None, description="最低月薪"),
    salary_max: int = Query(None, description="最高月薪"),
    experience_years_max: int = Query(None, description="最大经验年限"),
    education: str = Query("", description="学历要求"),
    platform: str = Query("", description="平台"),
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
):
    """搜索岗位列表（支持分页和多维度筛选）。"""
    platforms = [platform] if platform else None
    items, total = await job_service.search_jobs(
        keyword=keyword,
        city=city,
        district=district,
        salary_min=salary_min,
        salary_max=salary_max,
        experience_years_max=experience_years_max,
        education=education,
        platforms=platforms,
        page=page,
        per_page=per_page,
    )
    return SearchResponse(total=total, page=page, per_page=per_page, items=items)


@router.get("/jobs/stats", response_model=JobStats)
async def get_stats():
    """获取岗位统计数据。"""
    stats = await job_service.get_stats()
    return JobStats(**stats)


@router.get("/jobs/{job_id}", response_model=JobDetail)
async def get_job(job_id: int):
    """获取岗位详情。"""
    job = await job_service.get_job_detail(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="岗位不存在")
    return job
