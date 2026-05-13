"""Scraper orchestrator — manages scrape runs across platforms."""

import logging
import time
from datetime import datetime

from app.database.connection import get_db
from app.scraper.browser import BrowserManager
from app.scraper.rate_limiter import RateLimiter
from app.scraper.platform_zhaopin import ScraperZhaopin
from app.services import job_service

logger = logging.getLogger(__name__)


# Global instances (initialized on first use)
_browser: BrowserManager | None = None
_rate_limiter: RateLimiter | None = None


def _get_browser() -> BrowserManager:
    global _browser
    if _browser is None:
        _browser = BrowserManager()
    return _browser


def _get_limiter() -> RateLimiter:
    global _rate_limiter
    if _rate_limiter is None:
        _rate_limiter = RateLimiter()
    return _rate_limiter


async def run_scrape(
    platform: str = "51job",
    keyword: str = "直播",
    city: str = "",
    max_pages: int = 3,
) -> dict:
    """Run a scrape job and persist results. Returns run stats."""
    db = await get_db()

    # Create scrape run record
    cur = await db.execute(
        "INSERT INTO scrape_runs (platform, start_time, status) VALUES (?, ?, 'running')",
        (platform, datetime.now().isoformat()),
    )
    run_id = cur.lastrowid
    await db.commit()

    try:
        jobs = []
        browser = _get_browser()
        limiter = _get_limiter()

        await browser.start()

        if platform == "zhaopin":
            scraper = ScraperZhaopin(browser, limiter)
            jobs = await scraper.search(keyword=keyword, city=city, max_pages=max_pages)
        elif platform == "51job":
            from app.scraper.platform_51job import Scraper51Job
            scraper = Scraper51Job(browser, limiter)
            jobs = await scraper.search(keyword=keyword, city=city, max_pages=max_pages)
        else:
            raise ValueError(f"Unsupported platform: {platform}")

        # Persist
        inserted = await job_service.bulk_upsert_jobs(
            [scraper.to_dict(j) for j in jobs]
        )

        # Update run record
        await db.execute(
            """UPDATE scrape_runs
               SET status='success', end_time=?, jobs_found=?, jobs_inserted=?
               WHERE id=?""",
            (datetime.now().isoformat(), len(jobs), inserted, run_id),
        )
        await db.commit()

        logger.info(
            f"[Scraper] {platform}: {len(jobs)} found, {inserted} new"
        )
        return {"run_id": run_id, "found": len(jobs), "inserted": inserted}

    except Exception as e:
        logger.error(f"[Scraper] {platform} failed: {e}")
        await db.execute(
            """UPDATE scrape_runs
               SET status='failed', end_time=?, error_message=?
               WHERE id=?""",
            (datetime.now().isoformat(), str(e), run_id),
        )
        await db.commit()
        return {"run_id": run_id, "error": str(e)}


async def get_scrape_status() -> list[dict]:
    """Get recent scrape runs."""
    db = await get_db()
    cur = await db.execute(
        "SELECT * FROM scrape_runs ORDER BY start_time DESC LIMIT 20"
    )
    rows = await cur.fetchall()
    return [
        {
            "id": row["id"],
            "platform": row["platform"],
            "start_time": row["start_time"],
            "end_time": row["end_time"],
            "status": row["status"],
            "jobs_found": row["jobs_found"],
            "jobs_inserted": row["jobs_inserted"],
            "error_message": row["error_message"],
        }
        for row in rows
    ]
