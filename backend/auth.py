"""Password hashing (PBKDF2-HMAC-SHA256) and DB-backed session auth."""

from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

from .db import get_connection, jload

PBKDF2_ITERATIONS = 180_000
SESSION_DAYS = 14


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return derived.hex(), salt.hex()


def verify_password(password: str, stored_hash: str, stored_salt: str) -> bool:
    candidate, _ = hash_password(password, stored_salt)
    return hmac.compare_digest(candidate, stored_hash)


def create_session(user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    expires = (now + timedelta(days=SESSION_DAYS)).replace(microsecond=0).isoformat()
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO sessions (token, user_id, expires_at, created_at) VALUES (?, ?, ?, ?)",
            (token, user_id, expires, now.replace(microsecond=0).isoformat()),
        )
        conn.commit()
    finally:
        conn.close()
    return token


def delete_session(token: str | None) -> None:
    if not token:
        return
    conn = get_connection()
    try:
        conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
        conn.commit()
    finally:
        conn.close()


def get_user_by_token(token: str | None) -> dict[str, Any] | None:
    if not token:
        return None
    now_iso = utc_now_iso()
    conn = get_connection()
    try:
        row = conn.execute(
            """
            SELECT u.id, u.email, u.role, u.full_name, u.preferred_language, u.created_at,
                   p.education_level, p.field_of_interest, p.institution, p.graduation_year,
                   p.location, p.bio, p.current_skills_json, p.target_role_id,
                   p.linkedin_url, p.privacy_share_with_mentor, p.updated_at,
                   s.expires_at
            FROM sessions s
            JOIN users u ON u.id = s.user_id
            LEFT JOIN profiles p ON p.user_id = u.id
            WHERE s.token = ?
            """,
            (token,),
        ).fetchone()
        if not row:
            return None
        if row["expires_at"] < now_iso:
            conn.execute("DELETE FROM sessions WHERE token = ?", (token,))
            conn.commit()
            return None
        mentor_row = None
        if row["role"] == "mentor":
            mentor_row = conn.execute(
                "SELECT id, field, company, title FROM mentors WHERE user_id = ?",
                (row["id"],),
            ).fetchone()
        return {
            "id": row["id"],
            "email": row["email"],
            "role": row["role"],
            "full_name": row["full_name"],
            "preferred_language": row["preferred_language"],
            "created_at": row["created_at"],
            "profile": {
                "education_level": row["education_level"] or "",
                "field_of_interest": row["field_of_interest"] or "",
                "institution": row["institution"] or "",
                "graduation_year": row["graduation_year"] or "",
                "location": row["location"] or "",
                "bio": row["bio"] or "",
                "current_skills": jload(row["current_skills_json"], []),
                "target_role_id": row["target_role_id"],
                "linkedin_url": row["linkedin_url"] or "",
                "privacy_share_with_mentor": bool(
                    1 if row["privacy_share_with_mentor"] is None else row["privacy_share_with_mentor"]
                ),
                "updated_at": row["updated_at"] or row["created_at"],
            },
            "mentor_profile_id": mentor_row["id"] if mentor_row else None,
        }
    finally:
        conn.close()


def extract_token_from_headers(headers: Any) -> str | None:
    auth = headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        tok = auth[7:].strip()
        if tok:
            return tok
    cookie_header = headers.get("Cookie", "")
    if cookie_header:
        for part in cookie_header.split(";"):
            part = part.strip()
            if part.startswith("ggg_session="):
                val = part[len("ggg_session="):].strip()
                if val:
                    return val
    return None
