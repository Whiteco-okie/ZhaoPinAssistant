"""前程无忧 (51job.com) job scraper implementation."""

import re
import json
import logging
import urllib.parse

import httpx
from bs4 import BeautifulSoup

from app.scraper.base import BaseScraper, ScrapedJob
from app.scraper.parsers import (
    parse_salary_range,
    parse_experience,
    parse_education,
    extract_tags,
)

logger = logging.getLogger(__name__)


class Scraper51Job(BaseScraper):
    """Scraper for 前程无忧 (51job.com).

    51job renders listings server-side, so we use httpx + BeautifulSoup
    instead of Playwright for better performance.
    """

    PLATFORM_NAME = "51job"
    BASE_DELAY = 1.5

    # City codes for major cities in Guangdong
    CITY_CODES = {
        "": "000000",       # 全国
        "广州": "030200",
        "深圳": "040000",
        "珠海": "030400",
        "佛山": "031200",
        "东莞": "030600",
        "中山": "031000",
        "惠州": "031400",
        "广东": "030000",   # 全省
    }

    SEARCH_URL = "https://search.51job.com/list/{city_code},000000,0000,00,9,99,{keyword},2,{page}.html"

    HEADERS = {
        "User-Agent": (
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/130.0.0.0 Safari/537.36"
        ),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        "Referer": "https://www.51job.com/",
    }

    async def search(
        self, keyword: str, city: str = "", max_pages: int = 3
    ) -> list[ScrapedJob]:
        """Search 51job for jobs matching keyword in city."""
        city_code = self.CITY_CODES.get(city, "000000")
        encoded_keyword = urllib.parse.quote(keyword)
        all_jobs: list[ScrapedJob] = []

        async with httpx.AsyncClient(
            headers=self.HEADERS, timeout=30.0, follow_redirects=True
        ) as client:
            for page in range(1, max_pages + 1):
                url = self.SEARCH_URL.format(
                    city_code=city_code,
                    keyword=encoded_keyword,
                    page=page,
                )
                try:
                    resp = await client.get(url)
                    resp.raise_for_status()
                    html = resp.text
                except Exception as e:
                    logger.warning(f"[51job] Page {page} failed: {e}")
                    break

                jobs = self._parse_listing(html, keyword)
                if not jobs:
                    logger.info(f"[51job] No more jobs on page {page}")
                    break

                logger.info(
                    f"[51job] Page {page}: found {len(jobs)} jobs"
                )
                all_jobs.extend(jobs)

                # Rate limiting
                import asyncio
                await asyncio.sleep(self.BASE_DELAY)

        return all_jobs

    def _parse_listing(self, html: str, keyword: str) -> list[ScrapedJob]:
        """Parse search result page HTML into ScrapedJob objects."""
        soup = BeautifulSoup(html, "lxml")
        jobs = []

        # 51job uses a script tag with JSON data (window.__SEARCH_RESULT__)
        # Fallback: parse from DOM if JSON not found
        script = soup.find("script", string=re.compile(r"window.__SEARCH_RESULT__"))
        if script:
            return self._parse_from_json(script.string, keyword)

        # DOM-based parsing fallback
        job_items = soup.select(".joblist-item") or soup.select(".j_joblist") or soup.select(".el-job-item")
        if not job_items:
            # Try alternative selectors
            job_items = soup.select("div.j_joblist > div") or soup.select("div.joblist")

        for item in job_items:
            try:
                job = self._parse_item(item, keyword)
                if job:
                    jobs.append(job)
            except Exception as e:
                logger.debug(f"[51job] Skip item: {e}")

        return jobs

    def _parse_from_json(self, script_text: str, keyword: str) -> list[ScrapedJob]:
        """Parse jobs from embedded JSON data."""
        try:
            # Extract JSON object
            m = re.search(r"\{.*\}", script_text, re.DOTALL)
            if not m:
                return []
            data = json.loads(m.group())
            items = (
                data.get("engine_search_result", {})
                or data.get("result", {})
                or data.get("job", {})
            )
            if isinstance(items, dict):
                items = items.get("items", []) or items.get("list", [])
            if not isinstance(items, list):
                return []

            jobs = []
            for item in items:
                try:
                    title = item.get("job_name", item.get("title", ""))
                    if not title or keyword not in title:
                        continue

                    salary_text = item.get("providesalary", item.get("salary", ""))
                    salary_min, salary_max = parse_salary_range(salary_text)

                    city = item.get("workarea_text", item.get("city", ""))
                    district = item.get("workarea_district_text", item.get("district", ""))

                    exp_text = item.get("workyear", item.get("experience", ""))
                    exp_min, _ = parse_experience(exp_text)
                    edu = parse_education(item.get("degree", item.get("education", "")))

                    tags_str = item.get("welfare", "")
                    tags = extract_tags(tags_str) if tags_str else []

                    job = ScrapedJob(
                        external_id=str(item.get("jobid", item.get("id", ""))),
                        platform=self.PLATFORM_NAME,
                        job_url=item.get("job_url", item.get("href", "")),
                        title=title,
                        company_name=item.get("company_name", item.get("company", {}).get("name", "")),
                        company_industry=item.get("companyind", item.get("company", {}).get("industry", "")),
                        company_size=item.get("companysize", item.get("company", {}).get("size", "")),
                        salary_text=salary_text,
                        salary_min=salary_min,
                        salary_max=salary_max,
                        city=city,
                        district=district,
                        experience_text=exp_text,
                        experience_years_min=exp_min,
                        education=edu,
                        welfare_tags=tags,
                        publish_date=item.get("issuedate", item.get("publish_date", "")),
                    )
                    jobs.append(job)
                except Exception as e:
                    logger.debug(f"[51job] Skip JSON item: {e}")
                    continue
            return jobs
        except json.JSONDecodeError as e:
            logger.warning(f"[51job] JSON parse error: {e}")
            return []

    def _parse_item(self, item, keyword: str) -> ScrapedJob | None:
        """Parse a single DOM job item."""
        # Title
        title_el = (
            item.select_one(".job-title a")
            or item.select_one(".j_job_title a")
            or item.select_one(".infoTitle a")
            or item.select_one("a")
        )
        if not title_el:
            return None
        title = title_el.get_text(strip=True)
        if not title or keyword not in title:
            return None

        # Job URL and ID
        job_url = title_el.get("href", "")
        job_id = re.search(r"/(\d+)\.html", job_url)
        external_id = job_id.group(1) if job_id else str(hash(job_url))

        # Company
        company_el = (
            item.select_one(".company-name a")
            or item.select_one(".j_job_company a")
            or item.select_one(".com_name a")
        )
        company_name = company_el.get_text(strip=True) if company_el else ""

        # Salary
        salary_el = (
            item.select_one(".job-salary")
            or item.select_one(".j_job_salary")
            or item.select_one(".sal")
        )
        salary_text = salary_el.get_text(strip=True) if salary_el else ""
        salary_min, salary_max = parse_salary_range(salary_text) if salary_text else (None, None)

        # City / location
        city_el = (
            item.select_one(".job-location")
            or item.select_one(".j_job_city")
            or item.select_one(".loc")
        )
        city_text = city_el.get_text(strip=True) if city_el else ""

        # Split city/district
        city = city_text
        district = ""
        if city_text and "·" in city_text:
            parts = city_text.split("·")
            city = parts[0].strip()
            district = parts[1].strip()

        # Experience & education
        info_el = (
            item.select_one(".job-info")
            or item.select_one(".j_job_info")
            or item.select_one(".info")
        )
        exp_text = ""
        edu_text = ""
        if info_el:
            spans = info_el.select("span")
            for span in spans:
                text = span.get_text(strip=True)
                if "经验" in text or "年" in text:
                    exp_text = text
                elif "本科" in text or "大专" in text or "学历" in text:
                    edu_text = text

        exp_min, _ = parse_experience(exp_text)
        edu = parse_education(edu_text)

        # Tags
        tags_el = (
            item.select_one(".job-tags")
            or item.select_one(".j_job_tags")
            or item.select_one(".tags")
        )
        tags = extract_tags(tags_el.get_text(strip=True)) if tags_el else []

        # Publish date
        date_el = (
            item.select_one(".job-date")
            or item.select_one(".j_job_date")
            or item.select_one(".time")
        )
        publish_date = date_el.get_text(strip=True) if date_el else ""

        return ScrapedJob(
            external_id=external_id,
            platform=self.PLATFORM_NAME,
            job_url=job_url,
            title=title,
            company_name=company_name,
            salary_text=salary_text,
            salary_min=salary_min,
            salary_max=salary_max,
            city=city,
            district=district,
            experience_text=exp_text,
            experience_years_min=exp_min,
            education=edu,
            welfare_tags=tags,
            publish_date=publish_date,
        )
