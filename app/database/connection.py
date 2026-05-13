"""SQLite connection management with aiosqlite."""

import aiosqlite
from app.config import settings

_db: aiosqlite.Connection | None = None


async def get_db() -> aiosqlite.Connection:
    """Get the shared database connection (singleton per event loop)."""
    global _db
    if _db is None:
        _db = await aiosqlite.connect(settings.db_path)
        _db.row_factory = aiosqlite.Row
        await _db.execute("PRAGMA journal_mode=WAL")
        await _db.execute("PRAGMA foreign_keys=ON")
    return _db


async def close_db():
    """Close the database connection."""
    global _db
    if _db:
        await _db.close()
        _db = None


async def init_db():
    """Initialize database — create tables if they don't exist."""
    db = await get_db()
    from app.database.schema import CREATE_TABLES
    for statement in CREATE_TABLES:
        await db.execute(statement)
    # Migration: add username column + index to existing conversations table
    try:
        await db.execute("ALTER TABLE chat_conversations ADD COLUMN username TEXT DEFAULT '' NOT NULL")
    except Exception:
        pass  # Column already exists
    try:
        await db.execute("CREATE INDEX IF NOT EXISTS idx_conversations_username ON chat_conversations (username)")
    except Exception:
        pass
    await db.commit()
