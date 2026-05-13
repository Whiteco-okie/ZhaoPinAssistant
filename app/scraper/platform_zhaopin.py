"""智联招聘 (zhaopin.com) job scraper implementation."""

import re
import json
import logging
import urllib.parse

from app.scraper.base import BaseScraper, ScrapedJob
from app.scraper.parsers import (
    parse_salary_range,
    parse_experience,
    parse_education,
    extract_tags,
)

logger = logging.getLogger(__name__)

# Guangdong cities for filtering
GUANGDONG_CITIES = {"广州", "深圳", "珠海", "佛山", "东莞", "中山", "惠州", "江门", "肇庆", "汕头", "揭阳", "梅州", "汕尾", "河源", "清远", "韶关", "茂名", "湛江", "阳江", "云浮", "潮州"}


class ScraperZhaopin(BaseScraper):
    """Scraper for 智联招聘 (zhaopin.com)."""

    PLATFORM_NAME = "zhaopin"
    BASE_DELAY = 2.5

    BASE_URL = "https://www.zhaopin.com/sou/?kw={keyword}&ps=20"

    async def search(
        self, keyword: str, city: str = "", max_pages: int = 5
    ) -> list[ScrapedJob]:
        """Search 智联招聘 for jobs.

        Uses city name for server-side filtering when a specific city is given.
        When city="" or city="广东", fetches broadly and filters for Guangdong.
        """
        context = await self.browser.get_context("zhaopin")
        target_cities = self._get_target_cities(city)
        all_jobs: list[ScrapedJob] = []

        for page_num in range(1, max_pages + 1):
            url = self.BASE_URL.format(keyword=urllib.parse.quote(keyword))
            if page_num > 1:
                url += f"&p={page_num}"

            page = await context.new_page()
            try:
                await page.goto(url, wait_until="networkidle", timeout=30000)
                import asyncio
                await asyncio.sleep(2)  # Let JS finish rendering

                jobs_data = await self._extract_data(page)
                if not jobs_data:
                    logger.warning(f"[zhaopin] No jobs on page {page_num}")
                    break

                jobs = self._parse_jobs(jobs_data, keyword, target_cities)
                all_jobs.extend(jobs)

                logger.info(f"[zhaopin] Page {page_num}: {len(jobs)} Guangdong jobs")

                # Stop if this page returned no data (end of results)
                if len(jobs_data) < 20:
                    logger.info(f"[zhaopin] Page {page_num}: only {len(jobs_data)} results, reached end")
                    break

            except Exception as e:
                logger.warning(f"[zhaopin] Page {page_num} error: {e}")
                break
            finally:
                await page.close()

            import asyncio
            await asyncio.sleep(self.BASE_DELAY)

        return all_jobs

    def _get_target_cities(self, city: str) -> set:
        """Get the set of target cities based on the city parameter."""
        if not city or city == "广东":
            return GUANGDONG_CITIES
        # Single city specified
        return {city}

    async def _extract_data(self, page) -> list[dict] | None:
        """Extract positionList from page via JS evaluation."""
        try:
            return await page.evaluate("""() => {
                try {
                    const scripts = document.querySelectorAll("script");
                    for (const s of scripts) {
                        const t = s.textContent || "";
                        if (t.includes("__INITIAL_STATE__")) {
                            const m = t.match(/__INITIAL_STATE__\\s*=\\s*(\\{.+)/);
                            if (m) {
                                const d = JSON.parse(m[1].replace(/;$/, ""));
                                return d.positionList || null;
                            }
                        }
                    }
                    return null;
                } catch(e) { return null; }
            }""")
        except Exception:
            return None

    def _parse_jobs(
        self, position_list: list[dict], keyword: str, target_cities: set
    ) -> list[ScrapedJob]:
        """Parse and filter position list."""
        jobs = []

        for item in position_list:
            try:
                title = item.get("name", "")
                if not title:
                    continue

                # City filtering — workCity is a city name string
                city = item.get("workCity", "")
                if city not in target_cities:
                    continue

                salary_text = item.get("salary60", "")
                salary_min, salary_max = parse_salary_range(salary_text)

                district = item.get("cityDistrict", "")
                exp_text = item.get("workingExp", "")
                exp_min, _ = parse_experience(exp_text)
                edu = parse_education(item.get("education", ""))

                welfare = item.get("welfareLabel", "")
                tags = extract_tags(welfare) if welfare else []

                company_name = item.get("companyName", "")
                company_industry = item.get("industryName", "")
                company_size = item.get("companySize", "")

                job_url = item.get("positionUrl") or item.get("positionURL", "")

                publish_ts = item.get("publishTime", 0)
                publish_date = ""
                if publish_ts:
                    import datetime
                    try:
                        dt = datetime.datetime.fromtimestamp(publish_ts / 1000)
                        publish_date = dt.strftime("%Y-%m-%d")
                    except Exception:
                        publish_date = str(publish_ts)

                job_type = item.get("workType", "全职")

                job = ScrapedJob(
                    external_id=str(item.get("number", item.get("jobId", ""))),
                    platform=self.PLATFORM_NAME,
                    job_url=job_url,
                    title=title,
                    company_name=company_name,
                    company_industry=company_industry,
                    company_size=company_size,
                    salary_text=salary_text,
                    salary_min=salary_min,
                    salary_max=salary_max,
                    city=city,
                    district=district,
                    experience_text=exp_text,
                    experience_years_min=exp_min,
                    education=edu,
                    job_type=job_type,
                    welfare_tags=tags,
                    publish_date=publish_date,
                )
                jobs.append(job)

            except Exception as e:
                logger.debug(f"[zhaopin] Skip: {e}")
                continue

        return jobs
