"""Database schema — all CREATE TABLE statements."""

CREATE_TABLES = [
    """
    CREATE TABLE IF NOT EXISTS companies (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        name            TEXT NOT NULL,
        industry        TEXT DEFAULT '',
        size            TEXT DEFAULT '',
        financing_stage TEXT DEFAULT '',
        description     TEXT DEFAULT '',
        created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS jobs (
        id                   INTEGER PRIMARY KEY AUTOINCREMENT,
        external_id          TEXT NOT NULL,
        platform             TEXT NOT NULL,
        job_url              TEXT NOT NULL DEFAULT '',
        title                TEXT NOT NULL,
        company_id           INTEGER REFERENCES companies(id),
        salary_min           INTEGER,
        salary_max           INTEGER,
        salary_text          TEXT DEFAULT '',
        city                 TEXT DEFAULT '',
        district             TEXT DEFAULT '',
        address              TEXT DEFAULT '',
        experience_years_min INTEGER,
        experience_text      TEXT DEFAULT '',
        education            TEXT DEFAULT '',
        job_type             TEXT DEFAULT '全职',
        description          TEXT DEFAULT '',
        welfare_tags         TEXT DEFAULT '[]',
        requirements         TEXT DEFAULT '[]',
        publisher_name       TEXT DEFAULT '',
        publisher_title      TEXT DEFAULT '',
        publish_date         TEXT DEFAULT '',
        is_active            INTEGER DEFAULT 1,
        first_seen_at        TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        last_seen_at         TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(external_id, platform)
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_jobs_search
        ON jobs (city, salary_min, salary_max, experience_years_min, education, is_active)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_jobs_platform ON jobs (platform)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_jobs_title ON jobs (title)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_jobs_publish_date ON jobs (publish_date)
    """,
    """
    CREATE TABLE IF NOT EXISTS chat_conversations (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        title      TEXT DEFAULT '新对话',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS chat_messages (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        conversation_id  INTEGER NOT NULL REFERENCES chat_conversations(id) ON DELETE CASCADE,
        role             TEXT NOT NULL,
        content          TEXT NOT NULL,
        metadata         TEXT DEFAULT '{}',
        created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS search_history (
        id               INTEGER PRIMARY KEY AUTOINCREMENT,
        conversation_id  INTEGER REFERENCES chat_conversations(id),
        query_text       TEXT NOT NULL,
        structured_json  TEXT NOT NULL,
        result_count     INTEGER DEFAULT 0,
        created_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS scrape_runs (
        id             INTEGER PRIMARY KEY AUTOINCREMENT,
        platform       TEXT NOT NULL,
        start_time     TIMESTAMP NOT NULL,
        end_time       TIMESTAMP,
        status         TEXT DEFAULT 'running',
        jobs_found     INTEGER DEFAULT 0,
        jobs_inserted  INTEGER DEFAULT 0,
        error_message  TEXT DEFAULT '',
        created_at     TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS favorites (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        username   TEXT NOT NULL,
        job_id     INTEGER NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
        rating     INTEGER DEFAULT 0 CHECK(rating >= 0 AND rating <= 5),
        notes      TEXT DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        UNIQUE(username, job_id)
    )
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_favorites_username ON favorites (username)
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_favorites_job ON favorites (job_id)
    """,
]
