"""Job CRUD and search operations."""

import json
from datetime import datetime
from typing import Optional

from app.database.connection import get_db
from app.models.models import JobSummary


async def bulk_upsert_jobs(jobs: list[dict]) -> int:
    """Insert or update jobs in bulk. Returns number of inserted jobs."""
    db = await get_db()
    inserted = 0

    for job in jobs:
        # Upsert company
        company_name = job.pop("company_name", "")
        company_industry = job.pop("company_industry", "")
        company_size = job.pop("company_size", "")
        company_financing = job.pop("company_financing", "")

        if company_name:
            cur = await db.execute(
                "SELECT id FROM companies WHERE name = ?", (company_name,)
            )
            row = await cur.fetchone()
            if row:
                company_id = row["id"]
                await db.execute(
                    """UPDATE companies SET industry=?, size=?, financing_stage=?, updated_at=CURRENT_TIMESTAMP
                       WHERE id=?""",
                    (company_industry, company_size, company_financing, company_id),
                )
            else:
                cur = await db.execute(
                    """INSERT INTO companies (name, industry, size, financing_stage)
                       VALUES (?, ?, ?, ?)""",
                    (company_name, company_industry, company_size, company_financing),
                )
                company_id = cur.lastrowid
        else:
            company_id = None

        # Normalize welfare_tags
        tags = job.get("welfare_tags", [])
        if isinstance(tags, list):
            job["welfare_tags"] = json.dumps(tags, ensure_ascii=False)
        else:
            job["welfare_tags"] = json.dumps([])

        reqs = job.get("requirements", [])
        if isinstance(reqs, list):
            job["requirements"] = json.dumps(reqs, ensure_ascii=False)
        else:
            job["requirements"] = json.dumps([])

        # Upsert job
        external_id = job.get("external_id", "")
        platform = job.get("platform", "")

        if external_id and platform:
            cur = await db.execute(
                "SELECT id FROM jobs WHERE external_id = ? AND platform = ?",
                (external_id, platform),
            )
            existing = await cur.fetchone()
            if existing:
                await db.execute(
                    """UPDATE jobs SET last_seen_at=CURRENT_TIMESTAMP, is_active=1,
                       salary_min=?, salary_max=?, salary_text=?, title=?,
                       city=?, district=?, education=?, experience_text=?,
                       experience_years_min=?, description=?, welfare_tags=?,
                       requirements=?, publisher_name=?, job_url=?,
                       publish_date=?
                       WHERE id=?""",
                    (
                        job.get("salary_min"),
                        job.get("salary_max"),
                        job.get("salary_text", ""),
                        job.get("title", ""),
                        job.get("city", ""),
                        job.get("district", ""),
                        job.get("education", ""),
                        job.get("experience_text", ""),
                        job.get("experience_years_min"),
                        job.get("description", ""),
                        job.get("welfare_tags", "[]"),
                        job.get("requirements", "[]"),
                        job.get("publisher_name", ""),
                        job.get("job_url", ""),
                        job.get("publish_date", ""),
                        existing["id"],
                    ),
                )
            else:
                inserted += 1
                await db.execute(
                    """INSERT INTO jobs
                       (external_id, platform, job_url, title, company_id,
                        salary_min, salary_max, salary_text,
                        city, district, address,
                        experience_years_min, experience_text, education,
                        description, welfare_tags, requirements,
                        publisher_name, publisher_title, publish_date)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        external_id,
                        platform,
                        job.get("job_url", ""),
                        job.get("title", ""),
                        company_id,
                        job.get("salary_min"),
                        job.get("salary_max"),
                        job.get("salary_text", ""),
                        job.get("city", ""),
                        job.get("district", ""),
                        job.get("address", ""),
                        job.get("experience_years_min"),
                        job.get("experience_text", ""),
                        job.get("education", ""),
                        job.get("description", ""),
                        job.get("welfare_tags", "[]"),
                        job.get("requirements", "[]"),
                        job.get("publisher_name", ""),
                        job.get("publisher_title", ""),
                        job.get("publish_date", ""),
                    ),
                )

    await db.commit()
    return inserted


async def search_jobs(
    keyword: str = "",
    city: str = "",
    district: str = "",
    salary_min: Optional[int] = None,
    salary_max: Optional[int] = None,
    experience_years_max: Optional[int] = None,
    education: str = "",
    platforms: Optional[list[str]] = None,
    page: int = 1,
    per_page: int = 20,
) -> tuple[list[JobSummary], int]:
    """Search jobs with filters. Returns (items, total_count)."""
    db = await get_db()

    conditions = ["j.is_active = 1"]
    bindings = []

    if keyword:
        conditions.append("(j.title LIKE ? OR j.description LIKE ?)")
        bindings.extend([f"%{keyword}%", f"%{keyword}%"])

    if city:
        conditions.append("j.city = ?")
        bindings.append(city)

    if district:
        conditions.append("j.district = ?")
        bindings.append(district)

    if salary_min is not None:
        conditions.append("j.salary_max >= ?")
        bindings.append(salary_min)

    if salary_max is not None:
        conditions.append("(j.salary_min <= ? OR j.salary_min IS NULL)")
        bindings.append(salary_max)

    if experience_years_max is not None:
        conditions.append(
            "(j.experience_years_min <= ? OR j.experience_years_min IS NULL)"
        )
        bindings.append(experience_years_max)

    if education:
        conditions.append(
            "(j.education = ? OR j.education = '不限' OR j.education = '')"
        )
        bindings.append(education)

    if platforms:
        placeholders = ",".join("?" * len(platforms))
        conditions.append(f"j.platform IN ({placeholders})")
        bindings.extend(platforms)

    where = " AND ".join(conditions) if conditions else "1=1"

    # Count
    cur = await db.execute(
        f"SELECT COUNT(*) as cnt FROM jobs j WHERE {where}", bindings
    )
    row = await cur.fetchone()
    total = row["cnt"] if row else 0

    # Fetch
    offset = (page - 1) * per_page
    query = f"""
        SELECT j.*, c.name as company_name, c.industry as company_industry,
               c.size as company_size
        FROM jobs j
        LEFT JOIN companies c ON j.company_id = c.id
        WHERE {where}
        ORDER BY j.publish_date DESC, j.last_seen_at DESC
        LIMIT ? OFFSET ?
    """
    cur = await db.execute(query, bindings + [per_page, offset])
    rows = await cur.fetchall()

    items = []
    for row in rows:
        tags = json.loads(row["welfare_tags"]) if row["welfare_tags"] else []
        items.append(JobSummary(
            id=row["id"],
            title=row["title"],
            company_name=row["company_name"] or "",
            company_industry=row["company_industry"] or "",
            company_size=row["company_size"] or "",
            salary_min=row["salary_min"],
            salary_max=row["salary_max"],
            salary_text=row["salary_text"] or "",
            city=row["city"] or "",
            district=row["district"] or "",
            experience_text=row["experience_text"] or "",
            education=row["education"] or "",
            welfare_tags=tags,
            platform=row["platform"],
            publish_date=row["publish_date"] or "",
            job_url=row["job_url"] or "",
            job_type=row["job_type"] or "全职",
        ))

    return items, total


async def get_job_detail(job_id: int) -> Optional[dict]:
    """Get full job detail by id."""
    db = await get_db()
    cur = await db.execute(
        """SELECT j.*, c.name as company_name, c.industry as company_industry,
                  c.size as company_size, c.financing_stage, c.description as company_desc
           FROM jobs j
           LEFT JOIN companies c ON j.company_id = c.id
           WHERE j.id = ?""",
        (job_id,),
    )
    row = await cur.fetchone()
    if not row:
        return None

    return {
        "id": row["id"],
        "title": row["title"],
        "company_name": row["company_name"] or "",
        "company_industry": row["company_industry"] or "",
        "company_size": row["company_size"] or "",
        "company_financing": row["financing_stage"] or "",
        "company_desc": row["company_desc"] or "",
        "salary_min": row["salary_min"],
        "salary_max": row["salary_max"],
        "salary_text": row["salary_text"] or "",
        "city": row["city"] or "",
        "district": row["district"] or "",
        "address": row["address"] or "",
        "experience_text": row["experience_text"] or "",
        "education": row["education"] or "",
        "description": row["description"] or "",
        "welfare_tags": json.loads(row["welfare_tags"]) if row["welfare_tags"] else [],
        "requirements": json.loads(row["requirements"]) if row["requirements"] else [],
        "platform": row["platform"],
        "job_url": row["job_url"] or "",
        "publish_date": row["publish_date"] or "",
        "job_type": row["job_type"] or "全职",
        "publisher_name": row["publisher_name"] or "",
        "publisher_title": row["publisher_title"] or "",
    }


async def get_stats() -> dict:
    """Get job stats."""
    db = await get_db()

    cur = await db.execute("SELECT COUNT(*) as cnt FROM jobs WHERE is_active=1")
    total = (await cur.fetchone())["cnt"]

    cur = await db.execute(
        "SELECT platform, COUNT(*) as cnt FROM jobs WHERE is_active=1 GROUP BY platform"
    )
    by_platform = {row["platform"]: row["cnt"] for row in await cur.fetchall()}

    cur = await db.execute(
        "SELECT city, COUNT(*) as cnt FROM jobs WHERE is_active=1 AND city != '' GROUP BY city ORDER BY cnt DESC"
    )
    by_city = {row["city"]: row["cnt"] for row in await cur.fetchall()}

    return {"total_jobs": total, "by_platform": by_platform, "by_city": by_city}
