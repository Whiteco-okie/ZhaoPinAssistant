"""Favorites API — bookmark jobs with rating/心仪度."""

from fastapi import APIRouter, Header, HTTPException
from app.database.connection import get_db
from app.models.models import FavoriteCreate, FavoriteUpdate, FavoriteOut

router = APIRouter(prefix="/api/v1/favorites", tags=["favorites"])

_FAV_SELECT = """SELECT f.id, f.job_id, f.username, f.rating, f.notes,
                        f.created_at, f.updated_at,
                        j.title AS job_title, c.name AS company_name, j.salary_text,
                        j.city, j.district, j.platform, j.job_url
                   FROM favorites f
                   JOIN jobs j ON j.id = f.job_id
                   LEFT JOIN companies c ON c.id = j.company_id"""


def _normalize_username(x_username: str) -> str:
    u = x_username.strip()
    if not u:
        raise HTTPException(status_code=400, detail="缺少用户名")
    return u


@router.get("", response_model=list[FavoriteOut])
async def list_favorites(
    x_username: str = Header(default="", alias="X-Username"),
):
    """获取当前用户的所有收藏（按心仪度降序）。"""
    username = _normalize_username(x_username)
    db = await get_db()
    cur = await db.execute(
        f"{_FAV_SELECT} WHERE f.username = ? ORDER BY f.rating DESC, f.updated_at DESC",
        (username,),
    )
    return [FavoriteOut(**row) for row in await cur.fetchall()]


@router.post("", response_model=FavoriteOut)
async def add_favorite(
    body: FavoriteCreate,
    x_username: str = Header(default="", alias="X-Username"),
):
    """收藏一个岗位并评分。"""
    username = _normalize_username(x_username)
    db = await get_db()

    cur = await db.execute(
        "SELECT id FROM jobs WHERE id = ?", (body.job_id,),
    )
    if not await cur.fetchone():
        raise HTTPException(status_code=404, detail="岗位不存在")

    await db.execute(
        """INSERT INTO favorites (username, job_id, rating, notes)
           VALUES (?, ?, ?, ?)
           ON CONFLICT(username, job_id) DO UPDATE SET
               rating = excluded.rating,
               notes = excluded.notes,
               updated_at = CURRENT_TIMESTAMP""",
        (username, body.job_id, body.rating, body.notes),
    )
    await db.commit()

    cur = await db.execute(
        f"{_FAV_SELECT} WHERE f.username = ? AND f.job_id = ?",
        (username, body.job_id),
    )
    return FavoriteOut(**await cur.fetchone())


@router.put("/{job_id}", response_model=FavoriteOut)
async def update_favorite(
    job_id: int,
    body: FavoriteUpdate,
    x_username: str = Header(default="", alias="X-Username"),
):
    """更新收藏评分或备注。"""
    username = _normalize_username(x_username)
    db = await get_db()

    cur = await db.execute(
        "SELECT id FROM favorites WHERE username = ? AND job_id = ?",
        (username, job_id),
    )
    if not await cur.fetchone():
        raise HTTPException(status_code=404, detail="未收藏该岗位")

    await db.execute(
        "UPDATE favorites SET rating = ?, notes = ?, updated_at = CURRENT_TIMESTAMP WHERE username = ? AND job_id = ?",
        (body.rating, body.notes, username, job_id),
    )
    await db.commit()

    cur = await db.execute(
        f"{_FAV_SELECT} WHERE f.username = ? AND f.job_id = ?",
        (username, job_id),
    )
    return FavoriteOut(**await cur.fetchone())


@router.get("/{job_id}")
async def get_favorite_status(
    job_id: int,
    x_username: str = Header(default="", alias="X-Username"),
):
    """查询某个岗位的收藏状态。"""
    username = _normalize_username(x_username)
    db = await get_db()
    cur = await db.execute(
        "SELECT id, rating, notes FROM favorites WHERE username = ? AND job_id = ?",
        (username, job_id),
    )
    row = await cur.fetchone()
    if not row:
        return {"favorited": False}
    return {"favorited": True, "id": row["id"], "rating": row["rating"], "notes": row["notes"]}


@router.delete("/{job_id}")
async def remove_favorite(
    job_id: int,
    x_username: str = Header(default="", alias="X-Username"),
):
    """取消收藏。"""
    username = _normalize_username(x_username)
    db = await get_db()
    await db.execute(
        "DELETE FROM favorites WHERE username = ? AND job_id = ?",
        (username, job_id),
    )
    await db.commit()
    return {"success": True}
