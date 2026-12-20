"""SQLite database schema, connection helper, and query utilities."""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("GGG_DATA_DIR", BASE_DIR / "data"))
DB_PATH = Path(os.environ.get("GGG_DB_PATH", DATA_DIR / "get_good_guide.db"))
UPLOAD_DIR = DATA_DIR / "uploads"

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    password_salt TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('student', 'graduate', 'mentor')),
    full_name TEXT NOT NULL,
    preferred_language TEXT NOT NULL DEFAULT 'en',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS profiles (
    user_id INTEGER PRIMARY KEY,
    education_level TEXT DEFAULT '',
    field_of_interest TEXT DEFAULT '',
    institution TEXT DEFAULT '',
    graduation_year TEXT DEFAULT '',
    location TEXT DEFAULT '',
    bio TEXT DEFAULT '',
    current_skills_json TEXT NOT NULL DEFAULT '[]',
    target_role_id INTEGER,
    linkedin_url TEXT DEFAULT '',
    privacy_share_with_mentor INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (target_role_id) REFERENCES careers (id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    expires_at TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS careers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    field TEXT NOT NULL,
    summary TEXT NOT NULL,
    salary_band TEXT NOT NULL,
    growth_outlook TEXT NOT NULL,
    degree_paths_json TEXT NOT NULL DEFAULT '[]',
    subjects_json TEXT NOT NULL DEFAULT '[]',
    admissions_steps_json TEXT NOT NULL DEFAULT '[]',
    certifications_json TEXT NOT NULL DEFAULT '[]',
    next_steps_json TEXT NOT NULL DEFAULT '[]',
    interest_weights_json TEXT NOT NULL DEFAULT '{}',
    personality_weights_json TEXT NOT NULL DEFAULT '{}',
    ability_weights_json TEXT NOT NULL DEFAULT '{}',
    required_skills_json TEXT NOT NULL DEFAULT '[]',
    nice_skills_json TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    provider TEXT NOT NULL,
    field TEXT NOT NULL,
    level TEXT NOT NULL,
    duration TEXT NOT NULL,
    format TEXT NOT NULL,
    is_free INTEGER NOT NULL DEFAULT 0,
    url TEXT NOT NULL,
    skills_json TEXT NOT NULL DEFAULT '[]',
    career_ids_json TEXT NOT NULL DEFAULT '[]',
    rationale TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    field TEXT NOT NULL,
    difficulty TEXT NOT NULL,
    duration TEXT NOT NULL,
    summary TEXT NOT NULL,
    deliverables_json TEXT NOT NULL DEFAULT '[]',
    skills_json TEXT NOT NULL DEFAULT '[]'
);

CREATE TABLE IF NOT EXISTS assessments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    answers_json TEXT NOT NULL,
    interest_scores_json TEXT NOT NULL,
    personality_scores_json TEXT NOT NULL,
    ability_scores_json TEXT NOT NULL,
    recommendations_json TEXT NOT NULL,
    action_plan_progress_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS resumes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    filename TEXT NOT NULL,
    content_type TEXT NOT NULL,
    raw_text TEXT NOT NULL,
    extracted_skills_json TEXT NOT NULL DEFAULT '[]',
    target_role_id INTEGER,
    ats_score INTEGER NOT NULL DEFAULT 0,
    ats_breakdown_json TEXT NOT NULL DEFAULT '{}',
    ats_feedback_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (target_role_id) REFERENCES careers (id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS skill_gaps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    target_role_id INTEGER NOT NULL,
    resume_id INTEGER,
    match_percent INTEGER NOT NULL DEFAULT 0,
    matched_skills_json TEXT NOT NULL DEFAULT '[]',
    missing_skills_json TEXT NOT NULL DEFAULT '[]',
    nice_missing_json TEXT NOT NULL DEFAULT '[]',
    suggestions_json TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (target_role_id) REFERENCES careers (id) ON DELETE CASCADE,
    FOREIGN KEY (resume_id) REFERENCES resumes (id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    company TEXT NOT NULL,
    company_domain TEXT NOT NULL,
    contact_email TEXT NOT NULL,
    field TEXT NOT NULL,
    job_type TEXT NOT NULL,
    location TEXT NOT NULL,
    is_remote INTEGER NOT NULL DEFAULT 0,
    salary_text TEXT NOT NULL,
    description TEXT NOT NULL,
    requirements_json TEXT NOT NULL DEFAULT '[]',
    career_ids_json TEXT NOT NULL DEFAULT '[]',
    application_url TEXT NOT NULL,
    verified_employer INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL CHECK (status IN ('verified', 'review', 'scam_flagged')),
    trust_score INTEGER NOT NULL DEFAULT 0,
    scam_checks_json TEXT NOT NULL DEFAULT '[]',
    posted_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS saved_jobs (
    user_id INTEGER NOT NULL,
    job_id INTEGER NOT NULL,
    state TEXT NOT NULL CHECK (state IN ('saved', 'applied')),
    updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, job_id),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (job_id) REFERENCES jobs (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS mentors (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    full_name TEXT NOT NULL,
    title TEXT NOT NULL,
    company TEXT NOT NULL,
    field TEXT NOT NULL,
    years_experience INTEGER NOT NULL DEFAULT 5,
    bio TEXT NOT NULL,
    specialties_json TEXT NOT NULL DEFAULT '[]',
    languages_json TEXT NOT NULL DEFAULT '["English"]',
    rating REAL NOT NULL DEFAULT 4.8,
    review_count INTEGER NOT NULL DEFAULT 12,
    hourly_label TEXT NOT NULL DEFAULT 'Free pilot session',
    next_slots_json TEXT NOT NULL DEFAULT '[]',
    avatar_initials TEXT NOT NULL,
    accent_color TEXT NOT NULL DEFAULT '#8B0000',
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    mentor_id INTEGER NOT NULL,
    slot_time TEXT NOT NULL,
    topic TEXT NOT NULL,
    student_notes TEXT NOT NULL DEFAULT '',
    include_ai_snapshot INTEGER NOT NULL DEFAULT 1,
    ai_snapshot_json TEXT NOT NULL DEFAULT '{}',
    status TEXT NOT NULL CHECK (status IN ('pending', 'accepted', 'declined', 'reviewed', 'completed', 'cancelled')) DEFAULT 'pending',
    mentor_decision_note TEXT NOT NULL DEFAULT '',
    accepted_at TEXT,
    mentor_feedback TEXT NOT NULL DEFAULT '',
    mentor_action_items_json TEXT NOT NULL DEFAULT '[]',
    reviewed_at TEXT,
    created_at TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (mentor_id) REFERENCES mentors (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS call_sessions (
    booking_id INTEGER PRIMARY KEY,
    started_at TEXT,
    mentor_joined INTEGER NOT NULL DEFAULT 0,
    mentee_joined INTEGER NOT NULL DEFAULT 0,
    mentor_last_seen TEXT,
    mentee_last_seen TEXT,
    shared_notes TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL,
    FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS call_messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL,
    sender_id INTEGER NOT NULL,
    sender_name TEXT NOT NULL,
    sender_role TEXT NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE CASCADE,
    FOREIGN KEY (sender_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS call_signals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER NOT NULL,
    sender_id INTEGER NOT NULL,
    signal_type TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (booking_id) REFERENCES bookings (id) ON DELETE CASCADE,
    FOREIGN KEY (sender_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_sessions_user ON sessions (user_id);
CREATE INDEX IF NOT EXISTS idx_assessments_user ON assessments (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_resumes_user ON resumes (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_skill_gaps_user ON skill_gaps (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_jobs_field_status ON jobs (field, status);
CREATE INDEX IF NOT EXISTS idx_bookings_user ON bookings (user_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_bookings_mentor ON bookings (mentor_id, status);
CREATE INDEX IF NOT EXISTS idx_call_messages_booking ON call_messages (booking_id, id);
CREATE INDEX IF NOT EXISTS idx_call_signals_booking ON call_signals (booking_id, id);
"""


def _run_migrations(conn: sqlite3.Connection) -> None:
    """Safely upgrade existing SQLite databases created by earlier versions."""
    prof_cols = {r["name"] for r in conn.execute("PRAGMA table_info(profiles)").fetchall()}
    if "linkedin_url" not in prof_cols:
        conn.execute("ALTER TABLE profiles ADD COLUMN linkedin_url TEXT DEFAULT ''")

    # Ensure bookings table accepts 'accepted' and 'declined' statuses and new columns
    sql_row = conn.execute(
        "SELECT sql FROM sqlite_master WHERE type='table' AND name='bookings'"
    ).fetchone()
    if sql_row and "'accepted'" not in (sql_row["sql"] or ""):
        conn.execute("PRAGMA foreign_keys = OFF;")
        conn.execute(
            """
            CREATE TABLE bookings_new (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                mentor_id INTEGER NOT NULL,
                slot_time TEXT NOT NULL,
                topic TEXT NOT NULL,
                student_notes TEXT NOT NULL DEFAULT '',
                include_ai_snapshot INTEGER NOT NULL DEFAULT 1,
                ai_snapshot_json TEXT NOT NULL DEFAULT '{}',
                status TEXT NOT NULL CHECK (status IN ('pending', 'accepted', 'declined', 'reviewed', 'completed', 'cancelled')) DEFAULT 'pending',
                mentor_decision_note TEXT NOT NULL DEFAULT '',
                accepted_at TEXT,
                mentor_feedback TEXT NOT NULL DEFAULT '',
                mentor_action_items_json TEXT NOT NULL DEFAULT '[]',
                reviewed_at TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
                FOREIGN KEY (mentor_id) REFERENCES mentors (id) ON DELETE CASCADE
            )
            """
        )
        conn.execute(
            """
            INSERT INTO bookings_new (
                id, user_id, mentor_id, slot_time, topic, student_notes,
                include_ai_snapshot, ai_snapshot_json, status,
                mentor_feedback, mentor_action_items_json, reviewed_at, created_at
            )
            SELECT id, user_id, mentor_id, slot_time, topic, student_notes,
                   include_ai_snapshot, ai_snapshot_json, status,
                   mentor_feedback, mentor_action_items_json, reviewed_at, created_at
            FROM bookings
            """
        )
        conn.execute("DROP TABLE bookings")
        conn.execute("ALTER TABLE bookings_new RENAME TO bookings")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_bookings_user ON bookings (user_id, created_at DESC)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_bookings_mentor ON bookings (mentor_id, status)")
        conn.execute("PRAGMA foreign_keys = ON;")


def get_connection() -> sqlite3.Connection:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA journal_mode = WAL;")
    return conn


def init_db() -> None:
    conn = get_connection()
    try:
        conn.executescript(SCHEMA_SQL)
        _run_migrations(conn)
        conn.commit()
    finally:
        conn.close()


def jdump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def jload(raw: str | None, default: Any = None) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except (ValueError, TypeError):
        return default


def row_to_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None
