SCHEMA_SQL = [
    """
    CREATE TABLE IF NOT EXISTS articles (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        url TEXT NOT NULL,
        normalized_url TEXT NOT NULL,
        source_id TEXT,
        source_name TEXT,
        source_type TEXT,
        published_at TEXT,
        fetched_at TEXT NOT NULL,
        content TEXT,
        summary TEXT,
        content_hash TEXT,
        language TEXT,
        topic TEXT,
        subtopic TEXT,
        entities_json TEXT,
        keywords_json TEXT,
        embedding_json TEXT,
        dedup_group_id TEXT,
        event_id TEXT,
        is_duplicate INTEGER DEFAULT 0,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS events (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        summary TEXT,
        topic TEXT,
        subtopic TEXT,
        first_seen_at TEXT NOT NULL,
        last_seen_at TEXT NOT NULL,
        main_entities_json TEXT,
        main_keywords_json TEXT,
        center_embedding_json TEXT,
        article_count INTEGER DEFAULT 0,
        source_count INTEGER DEFAULT 0,
        primary_article_id TEXT,
        engineering_stage TEXT,
        automation_level TEXT,
        novelty_score REAL,
        credibility_score REAL,
        impact_score REAL,
        relevance_score REAL,
        total_score REAL,
        grade TEXT,
        score_reason TEXT,
        scored_at TEXT,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS event_articles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id TEXT NOT NULL,
        article_id TEXT NOT NULL,
        relation_type TEXT,
        similarity_score REAL,
        is_primary_source INTEGER DEFAULT 0,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sources (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        url TEXT NOT NULL,
        source_type TEXT NOT NULL,
        trust_score REAL DEFAULT 50,
        enabled INTEGER DEFAULT 1,
        fetch_interval_hours INTEGER DEFAULT 24,
        last_fetched_at TEXT,
        last_success_at TEXT,
        last_error TEXT,
        success_count INTEGER DEFAULT 0,
        failure_count INTEGER DEFAULT 0,
        avg_fetch_latency_ms REAL,
        health_status TEXT DEFAULT 'unknown',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS topics (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        parent_id TEXT,
        level INTEGER NOT NULL,
        weight REAL DEFAULT 1.0,
        description TEXT,
        enabled INTEGER DEFAULT 1,
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS topic_keywords (
        id TEXT PRIMARY KEY,
        topic_id TEXT NOT NULL,
        keyword TEXT NOT NULL,
        alias TEXT,
        weight REAL DEFAULT 1.0,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS event_score_details (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        event_id TEXT NOT NULL,
        dimension TEXT NOT NULL,
        score REAL NOT NULL,
        signals_json TEXT NOT NULL,
        reason TEXT NOT NULL,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS user_feedback (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        target_type TEXT NOT NULL,
        target_id TEXT NOT NULL,
        feedback_type TEXT NOT NULL,
        note TEXT,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS reports (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        period_type TEXT NOT NULL,
        period_start TEXT NOT NULL,
        period_end TEXT NOT NULL,
        content_markdown TEXT NOT NULL,
        summary TEXT,
        top_events_json TEXT,
        created_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS alerts (
        id TEXT PRIMARY KEY,
        event_id TEXT,
        alert_type TEXT NOT NULL,
        title TEXT NOT NULL,
        message TEXT NOT NULL,
        severity TEXT NOT NULL,
        status TEXT DEFAULT 'new',
        created_at TEXT NOT NULL
    )
    """,
]


def run_migrations(connection) -> None:
    for statement in SCHEMA_SQL:
        connection.execute(statement)
    connection.commit()
