"""Admin endpoints — scrape control and status."""

from fastapi import APIRouter, HTTPException

from app.models.models import ScrapeRequest, ScrapeRunSummary
from app.scraper import scheduler

router = APIRouter(tags=["admin"], prefix="/api/v1/admin")


@router.post("/scrape/start")
async def start_scrape(req: ScrapeRequest):
    """手动触发爬取。"""
    try:
        result = await scheduler.run_scrape(
            platform=req.platform,
            keyword=req.keyword,
            city=req.city,
            max_pages=req.max_pages,
        )
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/scrape/status")
async def scrape_status():
    """获取爬取运行状态。"""
    runs = await scheduler.get_scrape_status()
    return runs
