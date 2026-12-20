"""Multi-threaded HTTP REST API and static SPA server for Get Good Guide."""

from __future__ import annotations

import email.parser
import email.policy
import json
import mimetypes
import os
import re
import sys
import traceback
import urllib.parse
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from .ai_engine import (
    ASSESSMENT_QUESTIONS,
    GUIDANCE_DISCLAIMER,
    TRAIT_LABELS,
    analyze_linkedin_profile,
    analyze_skill_gap,
    canonicalize_skill,
    evaluate_job_trust,
    recommend_careers,
    score_assessment,
    score_resume_ats,
)
from .auth import (
    SESSION_DAYS,
    create_session,
    delete_session,
    extract_token_from_headers,
    get_user_by_token,
    hash_password,
    utc_now_iso,
    verify_password,
)
from .db import BASE_DIR, UPLOAD_DIR, get_connection, init_db, jdump, jload
from .doc_parser import MAX_UPLOAD_BYTES, extract_resume_text
from .qr import qr_svg
from .seed import seed_database

FRONTEND_DIR = BASE_DIR / "frontend"
SUPPORTED_LANGUAGES = {
    "en", "es", "hi", "fr", "de", "pt", "zh", "ja", "ko", "ar", "ru", "it",
    "nl", "tr", "bn", "te", "ta", "mr", "kn", "ml", "gu", "pa", "ur", "id",
    "vi", "th", "pl", "sv", "sw", "fil", "fa", "uk",
}


def _load_careers(conn: Any) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM careers ORDER BY field, title").fetchall()
    return [
        {
            "id": r["id"],
            "slug": r["slug"],
            "title": r["title"],
            "field": r["field"],
            "summary": r["summary"],
            "salary_band": r["salary_band"],
            "growth_outlook": r["growth_outlook"],
            "degree_paths": jload(r["degree_paths_json"], []),
            "subjects": jload(r["subjects_json"], []),
            "admissions_steps": jload(r["admissions_steps_json"], []),
            "certifications": jload(r["certifications_json"], []),
            "next_steps": jload(r["next_steps_json"], []),
            "interest_weights": jload(r["interest_weights_json"], {}),
            "personality_weights": jload(r["personality_weights_json"], {}),
            "ability_weights": jload(r["ability_weights_json"], {}),
            "required_skills": jload(r["required_skills_json"], []),
            "nice_skills": jload(r["nice_skills_json"], []),
        }
        for r in rows
    ]


def _load_courses(conn: Any) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM courses ORDER BY field, is_free DESC, title").fetchall()
    return [
        {
            "id": r["id"],
            "title": r["title"],
            "provider": r["provider"],
            "field": r["field"],
            "level": r["level"],
            "duration": r["duration"],
            "format": r["format"],
            "is_free": bool(r["is_free"]),
            "url": r["url"],
            "skills": jload(r["skills_json"], []),
            "career_ids": jload(r["career_ids_json"], []),
            "rationale": r["rationale"],
        }
        for r in rows
    ]


def _load_projects(conn: Any) -> list[dict[str, Any]]:
    rows = conn.execute("SELECT * FROM projects ORDER BY field, title").fetchall()
    return [
        {
            "id": r["id"],
            "title": r["title"],
            "field": r["field"],
            "difficulty": r["difficulty"],
            "duration": r["duration"],
            "summary": r["summary"],
            "deliverables": jload(r["deliverables_json"], []),
            "skills": jload(r["skills_json"], []),
        }
        for r in rows
    ]


def _build_ai_snapshot(conn: Any, user: dict[str, Any]) -> dict[str, Any]:
    snap: dict[str, Any] = {
        "user_name": user["full_name"],
        "user_role": user["role"],
        "education_level": user["profile"].get("education_level", ""),
        "field_of_interest": user["profile"].get("field_of_interest", ""),
    }
    a_row = conn.execute(
        "SELECT recommendations_json, interest_scores_json, ability_scores_json, personality_scores_json, created_at FROM assessments WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT 1",
        (user["id"],),
    ).fetchone()
    if a_row:
        recs = jload(a_row["recommendations_json"], [])
        if recs:
            top = recs[0]
            snap["top_career"] = top.get("title")
            snap["match_score"] = top.get("match_score")
            snap["dimension_scores"] = top.get("dimension_scores")
            snap["top_three_careers"] = [
                {"title": r.get("title"), "match_score": r.get("match_score")}
                for r in recs[:3]
            ]

    r_row = conn.execute(
        "SELECT filename, ats_score, ats_feedback_json, target_role_id FROM resumes WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT 1",
        (user["id"],),
    ).fetchone()
    if r_row:
        fb = jload(r_row["ats_feedback_json"], {})
        snap["resume_filename"] = r_row["filename"]
        snap["ats_score"] = r_row["ats_score"]
        snap["ats_grade"] = fb.get("grade", "")
        snap["resume_weaknesses"] = fb.get("weaknesses", [])[:3]

    g_row = conn.execute(
        """
        SELECT sg.match_percent, sg.missing_skills_json, sg.matched_skills_json, c.title AS role_title
        FROM skill_gaps sg
        LEFT JOIN careers c ON c.id = sg.target_role_id
        WHERE sg.user_id = ?
        ORDER BY sg.created_at DESC, sg.id DESC LIMIT 1
        """,
        (user["id"],),
    ).fetchone()
    if g_row:
        snap["target_role"] = g_row["role_title"]
        snap["skill_match_percent"] = g_row["match_percent"]
        snap["missing_skills"] = jload(g_row["missing_skills_json"], [])
        snap["matched_skills"] = jload(g_row["matched_skills_json"], [])

    parts = []
    if snap.get("top_career"):
        parts.append(f"Top AI career match: {snap['top_career']} ({snap.get('match_score')}%).")
    if snap.get("target_role"):
        parts.append(
            f"Target role readiness: {snap['skill_match_percent']}% match for {snap['target_role']}."
        )
    if snap.get("ats_score") is not None:
        parts.append(f"Latest ATS resume score: {snap['ats_score']}/100.")
    snap["summary"] = " ".join(parts) if parts else "User has not yet generated AI results."
    return snap


def _parse_multipart(content_type: str, body: bytes) -> tuple[dict[str, str], dict[str, tuple[str, str, bytes]]]:
    """Parse multipart/form-data cleanly using stdlib email.parser."""
    fields: dict[str, str] = {}
    files: dict[str, tuple[str, str, bytes]] = {}
    raw_msg = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("latin-1") + body
    msg = email.parser.BytesParser(policy=email.policy.default).parsebytes(raw_msg)
    if not msg.is_multipart():
        return fields, files
    for part in msg.iter_parts():
        name = part.get_param("name", header="content-disposition")
        if not name:
            continue
        filename = part.get_filename()
        payload = part.get_payload(decode=True) or b""
        if filename:
            files[name] = (
                Path(filename).name,
                part.get_content_type() or "application/octet-stream",
                payload,
            )
        else:
            charset = part.get_content_charset() or "utf-8"
            fields[name] = payload.decode(charset, errors="replace")
    return fields, files


def _safe_filename(name: str) -> str:
    base = Path(name or "resume.txt").name
    cleaned = re.sub(r"[^A-Za-z0-9._\- ]+", "_", base).strip()
    return cleaned[:100] or "resume.txt"


class GGGHandler(BaseHTTPRequestHandler):
    server_version = "GetGoodGuide/1.0"

    def log_message(self, fmt: str, *args: Any) -> None:
        # Clean concise request logs
        sys.stdout.write(f"[GGG] {self.address_string()} - {fmt % args}\n")

    # ---- Response helpers ----
    def _send_security_headers(self) -> None:
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.send_header("Cache-Control", "no-store" if self.path.startswith("/api/") else "no-cache")

    def _send_json(
        self,
        payload: Any,
        status: int = 200,
        extra_headers: list[tuple[str, str]] | None = None,
    ) -> None:
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self._send_security_headers()
        if extra_headers:
            for k, v in extra_headers:
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)

    def _send_error(self, message: str, status: int = 400) -> None:
        self._send_json({"error": message}, status=status)

    def _read_body(self, limit: int = MAX_UPLOAD_BYTES + 262_144) -> bytes:
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ValueError("Invalid Content-Length header.")
        if length > limit:
            raise ValueError("Request payload too large.")
        return self.rfile.read(length) if length > 0 else b""

    def _read_json(self) -> dict[str, Any]:
        body = self._read_body(limit=2 * 1024 * 1024)
        if not body:
            return {}
        try:
            data = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise ValueError("Invalid JSON request body.") from exc
        if not isinstance(data, dict):
            raise ValueError("Expected a JSON object.")
        return data

    def _current_user(self) -> dict[str, Any] | None:
        token = extract_token_from_headers(self.headers)
        return get_user_by_token(token)

    def _require_user(self) -> dict[str, Any] | None:
        user = self._current_user()
        if not user:
            self._send_error("Authentication required. Please log in.", 401)
            return None
        return user

    def _cookie_header(self, token: str, clear: bool = False) -> tuple[str, str]:
        c = cookies.SimpleCookie()
        c["ggg_session"] = "" if clear else token
        c["ggg_session"]["path"] = "/"
        c["ggg_session"]["httponly"] = True
        c["ggg_session"]["samesite"] = "Lax"
        c["ggg_session"]["max-age"] = 0 if clear else SESSION_DAYS * 86400
        return ("Set-Cookie", c["ggg_session"].OutputString())

    # ---- HTTP verb dispatch ----
    def do_OPTIONS(self) -> None:
        self.send_response(204)
        self._send_security_headers()
        self.end_headers()

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_PATCH(self) -> None:
        self._dispatch("PATCH")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")

    def _dispatch(self, method: str) -> None:
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = urllib.parse.parse_qs(parsed.query)

        try:
            if path.startswith("/api/"):
                self._route_api(method, path, query)
            elif method == "GET":
                self._serve_static(path)
            else:
                self._send_error("Method not allowed.", 405)
        except ValueError as exc:
            self._send_error(str(exc), 400)
        except Exception as exc:
            traceback.print_exc()
            self._send_error(f"Internal server error: {exc}", 500)

    # ---- Static SPA file server ----
    def _serve_static(self, path: str) -> None:
        if path == "/":
            target = FRONTEND_DIR / "index.html"
        else:
            rel = path.lstrip("/")
            candidate = (FRONTEND_DIR / rel).resolve()
            if not str(candidate).startswith(str(FRONTEND_DIR.resolve())):
                self._send_error("Forbidden", 403)
                return
            if candidate.is_file():
                target = candidate
            elif "." not in Path(rel).name:
                target = FRONTEND_DIR / "index.html"
            else:
                self._send_error("Not found", 404)
                return

        content = target.read_bytes()
        ctype, _ = mimetypes.guess_type(str(target))
        if target.suffix == ".js":
            ctype = "application/javascript; charset=utf-8"
        elif target.suffix == ".css":
            ctype = "text/css; charset=utf-8"
        elif target.suffix == ".html":
            ctype = "text/html; charset=utf-8"
        elif target.suffix == ".svg":
            ctype = "image/svg+xml"
        elif not ctype:
            ctype = "application/octet-stream"

        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(content)))
        self._send_security_headers()
        self.end_headers()
        self.wfile.write(content)

    # ---- API router ----
    def _route_api(self, method: str, path: str, query: dict[str, list[str]]) -> None:
        def qget(key: str, default: str = "") -> str:
            vals = query.get(key)
            return vals[0] if vals else default

        # Health & Public overview
        if method == "GET" and path == "/api/health":
            self._send_json({"status": "ok", "service": "Get Good Guide"})
            return

        if method == "GET" and path == "/api/share/qr":
            target_url = qget("url").strip() or "http://127.0.0.1:8080/"
            svg = qr_svg(target_url)
            raw = svg.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self._send_security_headers()
            self.end_headers()
            self.wfile.write(raw)
            return

        if method == "GET" and path == "/api/public/overview":
            conn = get_connection()
            try:
                fields = [r["field"] for r in conn.execute("SELECT DISTINCT field FROM careers ORDER BY field").fetchall()]
                stats = {
                    "careers_count": conn.execute("SELECT COUNT(*) FROM careers").fetchone()[0],
                    "courses_count": conn.execute("SELECT COUNT(*) FROM courses").fetchone()[0],
                    "projects_count": conn.execute("SELECT COUNT(*) FROM projects").fetchone()[0],
                    "verified_jobs_count": conn.execute("SELECT COUNT(*) FROM jobs WHERE status = 'verified'").fetchone()[0],
                    "scams_blocked_count": conn.execute("SELECT COUNT(*) FROM jobs WHERE status = 'scam_flagged'").fetchone()[0],
                    "mentors_count": conn.execute("SELECT COUNT(*) FROM mentors").fetchone()[0],
                    "fields_count": len(fields),
                    "fields": fields,
                }
            finally:
                conn.close()
            self._send_json({"stats": stats, "disclaimer": GUIDANCE_DISCLAIMER})
            return

        if method == "GET" and path == "/api/careers":
            field = qget("field")
            conn = get_connection()
            try:
                items = _load_careers(conn)
                if field and field.lower() != "all":
                    items = [c for c in items if field.lower() in c["field"].lower()]
            finally:
                conn.close()
            self._send_json({"careers": items})
            return

        if method == "GET" and path == "/api/courses":
            field = qget("field")
            conn = get_connection()
            try:
                items = _load_courses(conn)
                if field and field.lower() != "all":
                    items = [c for c in items if field.lower() in c["field"].lower()]
            finally:
                conn.close()
            self._send_json({"courses": items})
            return

        if method == "GET" and path == "/api/assessment/questions":
            self._send_json(
                {
                    "questions": ASSESSMENT_QUESTIONS,
                    "trait_labels": TRAIT_LABELS,
                    "disclaimer": GUIDANCE_DISCLAIMER,
                }
            )
            return

        # ---- Authentication ----
        if method == "POST" and path == "/api/auth/signup":
            data = self._read_json()
            full_name = str(data.get("full_name", "")).strip()
            email_addr = str(data.get("email", "")).strip().lower()
            password = str(data.get("password", ""))
            role = str(data.get("role", "student")).strip().lower()
            lang = str(data.get("preferred_language", "en")).strip().lower()
            education_level = str(data.get("education_level", "")).strip()
            field_of_interest = str(data.get("field_of_interest", "Engineering & CS")).strip()

            if role not in ("student", "graduate"):
                raise ValueError("Please choose Student or Graduate / Job Seeker.")
            if not full_name or len(full_name) < 2:
                raise ValueError("Please enter your full name.")
            if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email_addr):
                raise ValueError("Please enter a valid email address.")
            if len(password) < 8:
                raise ValueError("Password must be at least 8 characters long.")
            if lang not in SUPPORTED_LANGUAGES:
                lang = "en"

            pw_hash, pw_salt = hash_password(password)
            now = utc_now_iso()
            conn = get_connection()
            try:
                existing = conn.execute("SELECT id FROM users WHERE email = ?", (email_addr,)).fetchone()
                if existing:
                    self._send_error("An account with this email already exists.", 409)
                    return
                cur = conn.execute(
                    """
                    INSERT INTO users (email, password_hash, password_salt, role, full_name, preferred_language, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (email_addr, pw_hash, pw_salt, role, full_name, lang, now),
                )
                uid = cur.lastrowid
                conn.execute(
                    """
                    INSERT INTO profiles (
                        user_id, education_level, field_of_interest, current_skills_json,
                        privacy_share_with_mentor, updated_at
                    ) VALUES (?, ?, ?, '[]', 1, ?)
                    """,
                    (uid, education_level, field_of_interest, now),
                )
                conn.commit()
            finally:
                conn.close()

            token = create_session(uid)
            user = get_user_by_token(token)
            self._send_json(
                {"user": user, "token": token},
                status=201,
                extra_headers=[self._cookie_header(token)],
            )
            return

        if method == "POST" and path == "/api/auth/login":
            data = self._read_json()
            email_addr = str(data.get("email", "")).strip().lower()
            password = str(data.get("password", ""))
            if not email_addr or not password:
                raise ValueError("Email and password are required.")
            conn = get_connection()
            try:
                row = conn.execute(
                    "SELECT id, password_hash, password_salt FROM users WHERE email = ?",
                    (email_addr,),
                ).fetchone()
            finally:
                conn.close()
            if not row or not verify_password(password, row["password_hash"], row["password_salt"]):
                self._send_error("Invalid email or password.", 401)
                return
            token = create_session(row["id"])
            user = get_user_by_token(token)
            self._send_json(
                {"user": user, "token": token},
                extra_headers=[self._cookie_header(token)],
            )
            return

        if method == "POST" and path == "/api/auth/logout":
            token = extract_token_from_headers(self.headers)
            delete_session(token)
            self._send_json({"ok": True}, extra_headers=[self._cookie_header("", clear=True)])
            return

        if method == "GET" and path == "/api/auth/me":
            user = self._require_user()
            if not user:
                return
            self._send_json({"user": user})
            return

        # ---- Profile Management ----
        if method == "PUT" and path == "/api/profile":
            user = self._require_user()
            if not user:
                return
            data = self._read_json()
            full_name = str(data.get("full_name", user["full_name"])).strip() or user["full_name"]
            lang = str(data.get("preferred_language", user["preferred_language"])).strip().lower()
            if lang not in SUPPORTED_LANGUAGES:
                lang = user["preferred_language"]

            raw_skills = data.get("current_skills", user["profile"]["current_skills"])
            if isinstance(raw_skills, str):
                skill_list = [canonicalize_skill(s) for s in raw_skills.split(",") if s.strip()]
            elif isinstance(raw_skills, list):
                skill_list = [canonicalize_skill(str(s)) for s in raw_skills if str(s).strip()]
            else:
                skill_list = user["profile"]["current_skills"]
            skill_list = sorted(set(skill_list))

            target_role_id = data.get("target_role_id", user["profile"]["target_role_id"])
            if target_role_id in ("", None):
                target_role_id = None
            else:
                target_role_id = int(target_role_id)

            privacy_share = 1 if data.get("privacy_share_with_mentor", user["profile"]["privacy_share_with_mentor"]) else 0
            now = utc_now_iso()

            conn = get_connection()
            try:
                if target_role_id is not None:
                    chk = conn.execute("SELECT id FROM careers WHERE id = ?", (target_role_id,)).fetchone()
                    if not chk:
                        target_role_id = None
                conn.execute(
                    "UPDATE users SET full_name = ?, preferred_language = ? WHERE id = ?",
                    (full_name, lang, user["id"]),
                )
                conn.execute(
                    """
                    UPDATE profiles
                    SET education_level = ?, field_of_interest = ?, institution = ?,
                        graduation_year = ?, location = ?, bio = ?,
                        current_skills_json = ?, target_role_id = ?, linkedin_url = ?,
                        privacy_share_with_mentor = ?, updated_at = ?
                    WHERE user_id = ?
                    """,
                    (
                        str(data.get("education_level", user["profile"]["education_level"])).strip(),
                        str(data.get("field_of_interest", user["profile"]["field_of_interest"])).strip(),
                        str(data.get("institution", user["profile"]["institution"])).strip(),
                        str(data.get("graduation_year", user["profile"]["graduation_year"])).strip(),
                        str(data.get("location", user["profile"]["location"])).strip(),
                        str(data.get("bio", user["profile"]["bio"])).strip(),
                        jdump(skill_list),
                        target_role_id,
                        str(data.get("linkedin_url", user["profile"].get("linkedin_url", ""))).strip(),
                        privacy_share,
                        now,
                        user["id"],
                    ),
                )
                conn.commit()
            finally:
                conn.close()

            updated = get_user_by_token(extract_token_from_headers(self.headers))
            self._send_json({"user": updated})
            return

        if method == "PUT" and path == "/api/profile/language":
            user = self._require_user()
            if not user:
                return
            data = self._read_json()
            lang = str(data.get("language", "en")).strip().lower()
            if lang not in SUPPORTED_LANGUAGES:
                raise ValueError("Unsupported language code.")
            conn = get_connection()
            try:
                conn.execute("UPDATE users SET preferred_language = ? WHERE id = ?", (lang, user["id"]))
                conn.commit()
            finally:
                conn.close()
            self._send_json({"preferred_language": lang})
            return

        # ---- Dashboard Overview ----
        if method == "GET" and path == "/api/dashboard":
            user = self._require_user()
            if not user:
                return
            conn = get_connection()
            try:
                a_row = conn.execute(
                    "SELECT id, recommendations_json, action_plan_progress_json, created_at FROM assessments WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT 1",
                    (user["id"],),
                ).fetchone()
                r_row = conn.execute(
                    "SELECT id, filename, ats_score, ats_feedback_json, created_at FROM resumes WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT 1",
                    (user["id"],),
                ).fetchone()
                g_row = conn.execute(
                    """
                    SELECT sg.match_percent, sg.missing_skills_json, c.title AS role_title, sg.created_at
                    FROM skill_gaps sg
                    LEFT JOIN careers c ON c.id = sg.target_role_id
                    WHERE sg.user_id = ? ORDER BY sg.created_at DESC, sg.id DESC LIMIT 1
                    """,
                    (user["id"],),
                ).fetchone()
                saved_count = conn.execute(
                    "SELECT COUNT(*) FROM saved_jobs WHERE user_id = ?", (user["id"],)
                ).fetchone()[0]
                verified_jobs_count = conn.execute(
                    "SELECT COUNT(*) FROM jobs WHERE status = 'verified'"
                ).fetchone()[0]
                scams_blocked_count = conn.execute(
                    "SELECT COUNT(*) FROM jobs WHERE status = 'scam_flagged'"
                ).fetchone()[0]
                bookings_count = conn.execute(
                    "SELECT COUNT(*) FROM bookings WHERE user_id = ?", (user["id"],)
                ).fetchone()[0]
                pending_reviews_count = 0
                if user["role"] == "mentor" and user.get("mentor_profile_id"):
                    pending_reviews_count = conn.execute(
                        "SELECT COUNT(*) FROM bookings WHERE mentor_id = ? AND status = 'pending'",
                        (user["mentor_profile_id"],),
                    ).fetchone()[0]
            finally:
                conn.close()

            top_rec = None
            plan_done = 0
            plan_total = 0
            if a_row:
                recs = jload(a_row["recommendations_json"], [])
                prog = jload(a_row["action_plan_progress_json"], {})
                if recs:
                    top_rec = {
                        "title": recs[0]["title"],
                        "field": recs[0]["field"],
                        "match_score": recs[0]["match_score"],
                        "career_id": recs[0]["career_id"],
                    }
                    plan_items = recs[0].get("action_plan", [])
                    plan_total = len(plan_items)
                    plan_done = sum(1 for item in plan_items if prog.get(item["id"]))

            self._send_json(
                {
                    "summary": {
                        "has_assessment": bool(a_row),
                        "top_recommendation": top_rec,
                        "action_plan_done": plan_done,
                        "action_plan_total": plan_total,
                        "has_resume": bool(r_row),
                        "latest_ats_score": r_row["ats_score"] if r_row else None,
                        "latest_resume_filename": r_row["filename"] if r_row else None,
                        "latest_skill_match": g_row["match_percent"] if g_row else None,
                        "target_role_title": g_row["role_title"] if g_row else None,
                        "missing_skills_count": len(jload(g_row["missing_skills_json"], [])) if g_row else 0,
                        "saved_jobs_count": saved_count,
                        "verified_jobs_count": verified_jobs_count,
                        "scams_blocked_count": scams_blocked_count,
                        "bookings_count": bookings_count,
                        "pending_reviews_count": pending_reviews_count,
                    },
                    "disclaimer": GUIDANCE_DISCLAIMER,
                }
            )
            return

        # ---- A. Student Guidance Module ----
        if method == "GET" and path == "/api/assessments/latest":
            user = self._require_user()
            if not user:
                return
            conn = get_connection()
            try:
                row = conn.execute(
                    "SELECT * FROM assessments WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT 1",
                    (user["id"],),
                ).fetchone()
            finally:
                conn.close()
            if not row:
                self._send_json({"assessment": None, "disclaimer": GUIDANCE_DISCLAIMER})
                return
            self._send_json(
                {
                    "assessment": {
                        "id": row["id"],
                        "answers": jload(row["answers_json"], {}),
                        "interest_scores": jload(row["interest_scores_json"], {}),
                        "personality_scores": jload(row["personality_scores_json"], {}),
                        "ability_scores": jload(row["ability_scores_json"], {}),
                        "recommendations": jload(row["recommendations_json"], []),
                        "action_plan_progress": jload(row["action_plan_progress_json"], {}),
                        "created_at": row["created_at"],
                    },
                    "trait_labels": TRAIT_LABELS,
                    "disclaimer": GUIDANCE_DISCLAIMER,
                }
            )
            return

        if method == "POST" and path == "/api/assessments":
            user = self._require_user()
            if not user:
                return
            data = self._read_json()
            answers = data.get("answers", {})
            if not isinstance(answers, dict) or not answers:
                raise ValueError("Please answer the assessment questions before submitting.")
            preferred_field = str(data.get("preferred_field", user["profile"].get("field_of_interest", ""))).strip()
            interest_scores, personality_scores, ability_scores = score_assessment(answers)

            conn = get_connection()
            try:
                careers = _load_careers(conn)
                courses = _load_courses(conn)
                recs = recommend_careers(
                    interest_scores,
                    personality_scores,
                    ability_scores,
                    careers,
                    courses,
                    preferred_field=preferred_field,
                    limit=6,
                )
                now = utc_now_iso()
                cur = conn.execute(
                    """
                    INSERT INTO assessments (
                        user_id, answers_json, interest_scores_json, personality_scores_json,
                        ability_scores_json, recommendations_json, action_plan_progress_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, '{}', ?)
                    """,
                    (
                        user["id"],
                        jdump(answers),
                        jdump(interest_scores),
                        jdump(personality_scores),
                        jdump(ability_scores),
                        jdump(recs),
                        now,
                    ),
                )
                a_id = cur.lastrowid
                # Auto-set target role if user hasn't picked one yet
                if recs and not user["profile"].get("target_role_id"):
                    conn.execute(
                        "UPDATE profiles SET target_role_id = ?, updated_at = ? WHERE user_id = ?",
                        (recs[0]["career_id"], now, user["id"]),
                    )
                conn.commit()
            finally:
                conn.close()

            self._send_json(
                {
                    "assessment": {
                        "id": a_id,
                        "answers": answers,
                        "interest_scores": interest_scores,
                        "personality_scores": personality_scores,
                        "ability_scores": ability_scores,
                        "recommendations": recs,
                        "action_plan_progress": {},
                        "created_at": now,
                    },
                    "trait_labels": TRAIT_LABELS,
                    "disclaimer": GUIDANCE_DISCLAIMER,
                },
                status=201,
            )
            return

        m_prog = re.match(r"^/api/assessments/(\d+)/progress$", path)
        if method == "PATCH" and m_prog:
            user = self._require_user()
            if not user:
                return
            a_id = int(m_prog.group(1))
            data = self._read_json()
            step_id = str(data.get("step_id", "")).strip()
            done = bool(data.get("done", False))
            if not step_id:
                raise ValueError("step_id is required.")
            conn = get_connection()
            try:
                row = conn.execute(
                    "SELECT action_plan_progress_json FROM assessments WHERE id = ? AND user_id = ?",
                    (a_id, user["id"]),
                ).fetchone()
                if not row:
                    self._send_error("Assessment not found.", 404)
                    return
                prog = jload(row["action_plan_progress_json"], {})
                prog[step_id] = done
                conn.execute(
                    "UPDATE assessments SET action_plan_progress_json = ? WHERE id = ? AND user_id = ?",
                    (jdump(prog), a_id, user["id"]),
                )
                conn.commit()
            finally:
                conn.close()
            self._send_json({"action_plan_progress": prog})
            return

        # ---- B. Graduate Job Readiness Module ----
        if method == "GET" and path == "/api/readiness/latest":
            user = self._require_user()
            if not user:
                return
            conn = get_connection()
            try:
                res_rows = conn.execute(
                    "SELECT id, filename, content_type, raw_text, extracted_skills_json, target_role_id, ats_score, ats_breakdown_json, ats_feedback_json, created_at FROM resumes WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT 10",
                    (user["id"],),
                ).fetchall()
                gap_row = conn.execute(
                    "SELECT * FROM skill_gaps WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT 1",
                    (user["id"],),
                ).fetchone()
                careers = _load_careers(conn)
            finally:
                conn.close()

            latest_resume = None
            history = []
            for idx, r in enumerate(res_rows):
                item = {
                    "id": r["id"],
                    "filename": r["filename"],
                    "content_type": r["content_type"],
                    "target_role_id": r["target_role_id"],
                    "ats_score": r["ats_score"],
                    "extracted_skills": jload(r["extracted_skills_json"], []),
                    "breakdown": jload(r["ats_breakdown_json"], []),
                    "feedback": jload(r["ats_feedback_json"], {}),
                    "created_at": r["created_at"],
                }
                if idx == 0:
                    item["raw_text_preview"] = (r["raw_text"] or "")[:1200]
                    latest_resume = item
                history.append(
                    {
                        "id": r["id"],
                        "filename": r["filename"],
                        "ats_score": r["ats_score"],
                        "target_role_id": r["target_role_id"],
                        "created_at": r["created_at"],
                    }
                )

            latest_gap = None
            if gap_row:
                role = next((c for c in careers if c["id"] == gap_row["target_role_id"]), None)
                matched = jload(gap_row["matched_skills_json"], [])
                missing = jload(gap_row["missing_skills_json"], [])
                nice_missing = jload(gap_row["nice_missing_json"], [])
                latest_gap = {
                    "id": gap_row["id"],
                    "target_role_id": gap_row["target_role_id"],
                    "target_role_title": role["title"] if role else "Selected Role",
                    "target_role_field": role["field"] if role else "",
                    "match_percent": gap_row["match_percent"],
                    "matched_skills": matched,
                    "missing_skills": missing,
                    "nice_missing": nice_missing,
                    "suggestions": jload(gap_row["suggestions_json"], []),
                    "explanation": (
                        f"Matched {len(matched)} skills vs. {len(missing)} core missing skills for "
                        f"{role['title'] if role else 'your target role'}."
                    ),
                    "created_at": gap_row["created_at"],
                }

            self._send_json(
                {
                    "latest_resume": latest_resume,
                    "resume_history": history,
                    "latest_skill_gap": latest_gap,
                    "disclaimer": GUIDANCE_DISCLAIMER,
                }
            )
            return

        if method == "POST" and path == "/api/readiness/resume":
            user = self._require_user()
            if not user:
                return
            ctype = self.headers.get("Content-Type", "")
            raw_text = ""
            filename = "Pasted_Resume.txt"
            doc_type = "text/plain"
            warning = None
            target_role_id_raw = ""

            if ctype.lower().startswith("multipart/form-data"):
                body = self._read_body()
                fields, files = _parse_multipart(ctype, body)
                target_role_id_raw = fields.get("target_role_id", "")
                if "resume" in files:
                    orig_name, doc_type, fbytes = files["resume"]
                    filename = _safe_filename(orig_name)
                    raw_text, warning = extract_resume_text(filename, fbytes)
                    # Persist private file inside user-scoped upload directory
                    user_dir = UPLOAD_DIR / f"user_{user['id']}"
                    user_dir.mkdir(parents=True, exist_ok=True)
                    dest = user_dir / f"{utc_now_iso().replace(':', '-')}_{filename}"
                    dest.write_bytes(fbytes)
                else:
                    raw_text = fields.get("resume_text", "").strip()
            else:
                data = self._read_json()
                raw_text = str(data.get("resume_text", "")).strip()
                filename = _safe_filename(str(data.get("filename", "Pasted_Resume.txt")))
                target_role_id_raw = str(data.get("target_role_id", "") or "")

            if len(raw_text) < 25:
                raise ValueError(
                    warning
                    or "Please upload a readable PDF/DOCX/TXT resume or paste at least a short resume summary."
                )

            conn = get_connection()
            try:
                careers = _load_careers(conn)
                courses = _load_courses(conn)
                projects = _load_projects(conn)
                target_role = None
                if target_role_id_raw:
                    try:
                        tid = int(target_role_id_raw)
                        target_role = next((c for c in careers if c["id"] == tid), None)
                    except ValueError:
                        pass
                if not target_role and user["profile"].get("target_role_id"):
                    target_role = next(
                        (c for c in careers if c["id"] == user["profile"]["target_role_id"]),
                        None,
                    )
                if not target_role and careers:
                    target_role = careers[0]

                ats = score_resume_ats(raw_text, target_role)
                now = utc_now_iso()
                r_cur = conn.execute(
                    """
                    INSERT INTO resumes (
                        user_id, filename, content_type, raw_text, extracted_skills_json,
                        target_role_id, ats_score, ats_breakdown_json, ats_feedback_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user["id"],
                        filename,
                        doc_type,
                        raw_text,
                        jdump(ats["extracted_skills"]),
                        target_role["id"] if target_role else None,
                        ats["score"],
                        jdump(ats["breakdown"]),
                        jdump(ats),
                        now,
                    ),
                )
                resume_id = r_cur.lastrowid

                gap = None
                if target_role:
                    gap = analyze_skill_gap(
                        target_role,
                        user["profile"].get("current_skills", []),
                        raw_text,
                        courses,
                        projects,
                    )
                    conn.execute(
                        """
                        INSERT INTO skill_gaps (
                            user_id, target_role_id, resume_id, match_percent,
                            matched_skills_json, missing_skills_json, nice_missing_json,
                            suggestions_json, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            user["id"],
                            target_role["id"],
                            resume_id,
                            gap["match_percent"],
                            jdump(gap["matched_skills"]),
                            jdump(gap["missing_skills"]),
                            jdump(gap["nice_missing"]),
                            jdump(gap["suggestions"]),
                            now,
                        ),
                    )
                    conn.execute(
                        "UPDATE profiles SET target_role_id = ?, updated_at = ? WHERE user_id = ?",
                        (target_role["id"], now, user["id"]),
                    )
                conn.commit()
            finally:
                conn.close()

            self._send_json(
                {
                    "resume": {
                        "id": resume_id,
                        "filename": filename,
                        "ats_score": ats["score"],
                        "extracted_skills": ats["extracted_skills"],
                        "breakdown": ats["breakdown"],
                        "feedback": ats,
                        "target_role_id": target_role["id"] if target_role else None,
                        "created_at": now,
                        "warning": warning,
                    },
                    "skill_gap": gap,
                    "disclaimer": GUIDANCE_DISCLAIMER,
                },
                status=201,
            )
            return

        if method == "POST" and path == "/api/readiness/linkedin":
            user = self._require_user()
            if not user:
                return
            ctype = self.headers.get("Content-Type", "")
            linkedin_url = ""
            profile_text = ""
            target_role_id_raw = ""
            warning = None

            if ctype.lower().startswith("multipart/form-data"):
                body = self._read_body()
                fields, files = _parse_multipart(ctype, body)
                linkedin_url = fields.get("linkedin_url", "").strip()
                profile_text = fields.get("profile_text", "").strip()
                target_role_id_raw = fields.get("target_role_id", "")
                if "linkedin_pdf" in files:
                    orig_name, _, fbytes = files["linkedin_pdf"]
                    extracted, warning = extract_resume_text(_safe_filename(orig_name), fbytes)
                    profile_text = (profile_text + "\n" + extracted).strip()
            else:
                data = self._read_json()
                linkedin_url = str(data.get("linkedin_url", "")).strip()
                profile_text = str(data.get("profile_text", "")).strip()
                target_role_id_raw = str(data.get("target_role_id", "") or "")

            if len(profile_text) < 20:
                raise ValueError(
                    warning
                    or "Please paste your LinkedIn Headline/About/Skills or upload your LinkedIn 'Save to PDF' export."
                )

            conn = get_connection()
            try:
                careers = _load_careers(conn)
                courses = _load_courses(conn)
                projects = _load_projects(conn)
                target_role = None
                if target_role_id_raw:
                    try:
                        tid = int(target_role_id_raw)
                        target_role = next((c for c in careers if c["id"] == tid), None)
                    except ValueError:
                        pass
                if not target_role and user["profile"].get("target_role_id"):
                    target_role = next((c for c in careers if c["id"] == user["profile"]["target_role_id"]), None)
                if not target_role and careers:
                    target_role = careers[0]

                li_res = analyze_linkedin_profile(linkedin_url, profile_text, target_role)
                ats = li_res["ats"]
                ats["linkedin_url"] = li_res["linkedin_url"]
                ats["linkedin_checklist"] = li_res["linkedin_checklist"]
                ats["linkedin_completeness"] = li_res["completeness_score"]
                ats["source"] = "linkedin"

                now = utc_now_iso()
                slug_part = li_res["linkedin_url"].rstrip("/").split("/")[-1][:40]
                fname = f"LinkedIn_{_safe_filename(slug_part)}.txt"
                r_cur = conn.execute(
                    """
                    INSERT INTO resumes (
                        user_id, filename, content_type, raw_text, extracted_skills_json,
                        target_role_id, ats_score, ats_breakdown_json, ats_feedback_json, created_at
                    ) VALUES (?, ?, 'text/linkedin', ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user["id"],
                        fname,
                        profile_text,
                        jdump(ats["extracted_skills"]),
                        target_role["id"] if target_role else None,
                        ats["score"],
                        jdump(ats["breakdown"]),
                        jdump(ats),
                        now,
                    ),
                )
                resume_id = r_cur.lastrowid

                merged_skills = sorted(set(user["profile"].get("current_skills", [])) | set(ats["extracted_skills"]))
                conn.execute(
                    "UPDATE profiles SET linkedin_url = ?, current_skills_json = ?, target_role_id = ?, updated_at = ? WHERE user_id = ?",
                    (li_res["linkedin_url"], jdump(merged_skills), target_role["id"] if target_role else None, now, user["id"]),
                )

                gap = None
                if target_role:
                    gap = analyze_skill_gap(target_role, merged_skills, profile_text, courses, projects)
                    conn.execute(
                        """
                        INSERT INTO skill_gaps (
                            user_id, target_role_id, resume_id, match_percent,
                            matched_skills_json, missing_skills_json, nice_missing_json,
                            suggestions_json, created_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            user["id"],
                            target_role["id"],
                            resume_id,
                            gap["match_percent"],
                            jdump(gap["matched_skills"]),
                            jdump(gap["missing_skills"]),
                            jdump(gap["nice_missing"]),
                            jdump(gap["suggestions"]),
                            now,
                        ),
                    )
                conn.commit()
            finally:
                conn.close()

            self._send_json(
                {
                    "linkedin": li_res,
                    "resume": {
                        "id": resume_id,
                        "filename": fname,
                        "ats_score": ats["score"],
                        "extracted_skills": ats["extracted_skills"],
                        "breakdown": ats["breakdown"],
                        "feedback": ats,
                        "target_role_id": target_role["id"] if target_role else None,
                        "created_at": now,
                        "warning": warning,
                    },
                    "skill_gap": gap,
                    "disclaimer": GUIDANCE_DISCLAIMER,
                },
                status=201,
            )
            return

        if method == "POST" and path == "/api/readiness/skill-gap":
            user = self._require_user()
            if not user:
                return
            data = self._read_json()
            tid = int(data.get("target_role_id", 0) or 0)
            extra_skills = data.get("skills")
            conn = get_connection()
            try:
                careers = _load_careers(conn)
                courses = _load_courses(conn)
                projects = _load_projects(conn)
                target_role = next((c for c in careers if c["id"] == tid), None)
                if not target_role:
                    raise ValueError("Please select a valid target role.")

                profile_skills = user["profile"].get("current_skills", [])
                if isinstance(extra_skills, list):
                    profile_skills = sorted({canonicalize_skill(str(s)) for s in extra_skills if str(s).strip()})
                    conn.execute(
                        "UPDATE profiles SET current_skills_json = ?, target_role_id = ?, updated_at = ? WHERE user_id = ?",
                        (jdump(profile_skills), target_role["id"], utc_now_iso(), user["id"]),
                    )
                else:
                    conn.execute(
                        "UPDATE profiles SET target_role_id = ?, updated_at = ? WHERE user_id = ?",
                        (target_role["id"], utc_now_iso(), user["id"]),
                    )

                r_row = conn.execute(
                    "SELECT id, raw_text FROM resumes WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT 1",
                    (user["id"],),
                ).fetchone()
                res_id = r_row["id"] if r_row else None
                res_text = r_row["raw_text"] if r_row else ""

                gap = analyze_skill_gap(target_role, profile_skills, res_text, courses, projects)
                now = utc_now_iso()
                conn.execute(
                    """
                    INSERT INTO skill_gaps (
                        user_id, target_role_id, resume_id, match_percent,
                        matched_skills_json, missing_skills_json, nice_missing_json,
                        suggestions_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        user["id"],
                        target_role["id"],
                        res_id,
                        gap["match_percent"],
                        jdump(gap["matched_skills"]),
                        jdump(gap["missing_skills"]),
                        jdump(gap["nice_missing"]),
                        jdump(gap["suggestions"]),
                        now,
                    ),
                )
                conn.commit()
            finally:
                conn.close()

            self._send_json({"skill_gap": gap, "disclaimer": GUIDANCE_DISCLAIMER})
            return

        m_del_res = re.match(r"^/api/resumes/(\d+)$", path)
        if method == "DELETE" and m_del_res:
            user = self._require_user()
            if not user:
                return
            rid = int(m_del_res.group(1))
            conn = get_connection()
            try:
                cur = conn.execute(
                    "DELETE FROM resumes WHERE id = ? AND user_id = ?",
                    (rid, user["id"]),
                )
                conn.commit()
                if cur.rowcount == 0:
                    self._send_error("Resume not found.", 404)
                    return
            finally:
                conn.close()
            self._send_json({"deleted": True})
            return

        # ---- C. Safer Job Search Module ----
        if method == "GET" and path == "/api/jobs":
            user = self._current_user()
            field = qget("field")
            job_type = qget("type")
            search_q = qget("q").lower().strip()
            include_flagged = qget("include_flagged", "0") == "1"
            recommended_only = qget("recommended_only", "0") == "1"

            conn = get_connection()
            try:
                rows = conn.execute("SELECT * FROM jobs ORDER BY trust_score DESC, posted_at DESC").fetchall()
                saved_map: dict[int, str] = {}
                rec_career_ids: set[int] = set()
                if user:
                    for sr in conn.execute(
                        "SELECT job_id, state FROM saved_jobs WHERE user_id = ?", (user["id"],)
                    ).fetchall():
                        saved_map[sr["job_id"]] = sr["state"]
                    if user["profile"].get("target_role_id"):
                        rec_career_ids.add(user["profile"]["target_role_id"])
                    a_row = conn.execute(
                        "SELECT recommendations_json FROM assessments WHERE user_id = ? ORDER BY created_at DESC, id DESC LIMIT 1",
                        (user["id"],),
                    ).fetchone()
                    if a_row:
                        for rec in jload(a_row["recommendations_json"], [])[:3]:
                            rec_career_ids.add(rec["career_id"])

                total_flagged = sum(1 for r in rows if r["status"] == "scam_flagged")
                total_verified = sum(1 for r in rows if r["status"] == "verified")
                total_review = sum(1 for r in rows if r["status"] == "review")

                jobs_out = []
                for r in rows:
                    if not include_flagged and r["status"] == "scam_flagged":
                        continue
                    if field and field.lower() != "all" and field.lower() not in r["field"].lower():
                        continue
                    if job_type and job_type.lower() != "all" and job_type.lower() != r["job_type"].lower():
                        continue
                    if search_q:
                        hay = f"{r['title']} {r['company']} {r['description']} {r['field']} {r['location']}".lower()
                        if search_q not in hay:
                            continue
                    c_ids = jload(r["career_ids_json"], [])
                    is_match = bool(rec_career_ids & set(c_ids))
                    if recommended_only and not is_match:
                        continue
                    jobs_out.append(
                        {
                            "id": r["id"],
                            "title": r["title"],
                            "company": r["company"],
                            "company_domain": r["company_domain"],
                            "contact_email": r["contact_email"],
                            "field": r["field"],
                            "job_type": r["job_type"],
                            "location": r["location"],
                            "is_remote": bool(r["is_remote"]),
                            "salary_text": r["salary_text"],
                            "description": r["description"],
                            "requirements": jload(r["requirements_json"], []),
                            "career_ids": c_ids,
                            "application_url": r["application_url"],
                            "verified_employer": bool(r["verified_employer"]),
                            "status": r["status"],
                            "trust_score": r["trust_score"],
                            "scam_checks": jload(r["scam_checks_json"], []),
                            "posted_at": r["posted_at"],
                            "saved_state": saved_map.get(r["id"]),
                            "matches_guidance": is_match,
                        }
                    )
            finally:
                conn.close()

            self._send_json(
                {
                    "jobs": jobs_out,
                    "stats": {
                        "verified": total_verified,
                        "review": total_review,
                        "scam_flagged": total_flagged,
                    },
                    "disclaimer": GUIDANCE_DISCLAIMER,
                }
            )
            return

        if method == "POST" and path == "/api/jobs/check":
            data = self._read_json()
            if not (data.get("description") or data.get("contact_email") or data.get("company_domain")):
                raise ValueError("Please provide at least a description, email, or domain to analyze.")
            result = evaluate_job_trust(data)
            self._send_json({"result": result, "disclaimer": GUIDANCE_DISCLAIMER})
            return

        m_save_job = re.match(r"^/api/jobs/(\d+)/save$", path)
        if method == "POST" and m_save_job:
            user = self._require_user()
            if not user:
                return
            job_id = int(m_save_job.group(1))
            data = self._read_json()
            state = str(data.get("state", "saved")).strip().lower()
            conn = get_connection()
            try:
                chk = conn.execute("SELECT id, status FROM jobs WHERE id = ?", (job_id,)).fetchone()
                if not chk:
                    self._send_error("Job listing not found.", 404)
                    return
                if state in ("none", "remove", ""):
                    conn.execute(
                        "DELETE FROM saved_jobs WHERE user_id = ? AND job_id = ?",
                        (user["id"], job_id),
                    )
                    new_state = None
                else:
                    if state not in ("saved", "applied"):
                        raise ValueError("Invalid job state.")
                    if state == "applied" and chk["status"] == "scam_flagged":
                        raise ValueError("This listing is flagged as a likely scam and blocked from direct tracking.")
                    conn.execute(
                        """
                        INSERT INTO saved_jobs (user_id, job_id, state, updated_at)
                        VALUES (?, ?, ?, ?)
                        ON CONFLICT(user_id, job_id) DO UPDATE SET state = excluded.state, updated_at = excluded.updated_at
                        """,
                        (user["id"], job_id, state, utc_now_iso()),
                    )
                    new_state = state
                conn.commit()
            finally:
                conn.close()
            self._send_json({"job_id": job_id, "saved_state": new_state})
            return

        # ---- D. Optional Human Mentors & Review Workflow ----
        if method == "GET" and path == "/api/mentors":
            field = qget("field")
            lang = qget("language")
            conn = get_connection()
            try:
                rows = conn.execute("SELECT * FROM mentors ORDER BY rating DESC, review_count DESC").fetchall()
                mentors = []
                for r in rows:
                    langs = jload(r["languages_json"], ["English"])
                    if field and field.lower() != "all" and field.lower() not in r["field"].lower():
                        continue
                    if lang and lang.lower() != "all" and not any(lang.lower() in l.lower() for l in langs):
                        continue
                    mentors.append(
                        {
                            "id": r["id"],
                            "full_name": r["full_name"],
                            "title": r["title"],
                            "company": r["company"],
                            "field": r["field"],
                            "years_experience": r["years_experience"],
                            "bio": r["bio"],
                            "specialties": jload(r["specialties_json"], []),
                            "languages": langs,
                            "rating": r["rating"],
                            "review_count": r["review_count"],
                            "hourly_label": r["hourly_label"],
                            "next_slots": jload(r["next_slots_json"], []),
                            "avatar_initials": r["avatar_initials"],
                            "accent_color": r["accent_color"],
                        }
                    )
            finally:
                conn.close()
            self._send_json({"mentors": mentors})
            return

        if method == "POST" and path == "/api/bookings":
            user = self._require_user()
            if not user:
                return
            data = self._read_json()
            mentor_id = int(data.get("mentor_id", 0) or 0)
            slot_time = str(data.get("slot_time", "")).strip()
            topic = str(data.get("topic", "")).strip()
            student_notes = str(data.get("student_notes", "")).strip()
            want_snapshot = bool(data.get("include_ai_snapshot", True)) and user["profile"].get(
                "privacy_share_with_mentor", True
            )

            if not mentor_id or not slot_time or not topic:
                raise ValueError("Please select a mentor, time slot, and discussion topic.")

            conn = get_connection()
            try:
                m_row = conn.execute("SELECT id, full_name FROM mentors WHERE id = ?", (mentor_id,)).fetchone()
                if not m_row:
                    self._send_error("Mentor not found.", 404)
                    return
                snapshot = _build_ai_snapshot(conn, user) if want_snapshot else {}
                now = utc_now_iso()
                cur = conn.execute(
                    """
                    INSERT INTO bookings (
                        user_id, mentor_id, slot_time, topic, student_notes,
                        include_ai_snapshot, ai_snapshot_json, status,
                        mentor_feedback, mentor_action_items_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', '', '[]', ?)
                    """,
                    (
                        user["id"],
                        mentor_id,
                        slot_time,
                        topic,
                        student_notes,
                        1 if want_snapshot else 0,
                        jdump(snapshot),
                        now,
                    ),
                )
                b_id = cur.lastrowid
                conn.commit()
            finally:
                conn.close()
            self._send_json(
                {
                    "booking": {
                        "id": b_id,
                        "mentor_id": mentor_id,
                        "mentor_name": m_row["full_name"],
                        "slot_time": slot_time,
                        "topic": topic,
                        "student_notes": student_notes,
                        "include_ai_snapshot": want_snapshot,
                        "status": "pending",
                        "created_at": now,
                    }
                },
                status=201,
            )
            return

        if method == "GET" and path == "/api/bookings/mine":
            user = self._require_user()
            if not user:
                return
            conn = get_connection()
            try:
                rows = conn.execute(
                    """
                    SELECT b.*, m.full_name AS mentor_name, m.title AS mentor_title,
                           m.company AS mentor_company, m.avatar_initials, m.accent_color
                    FROM bookings b
                    JOIN mentors m ON m.id = b.mentor_id
                    WHERE b.user_id = ?
                    ORDER BY b.created_at DESC, b.id DESC
                    """,
                    (user["id"],),
                ).fetchall()
            finally:
                conn.close()
            bookings = [
                {
                    "id": r["id"],
                    "mentor_id": r["mentor_id"],
                    "mentor_name": r["mentor_name"],
                    "mentor_title": r["mentor_title"],
                    "mentor_company": r["mentor_company"],
                    "avatar_initials": r["avatar_initials"],
                    "accent_color": r["accent_color"],
                    "slot_time": r["slot_time"],
                    "topic": r["topic"],
                    "student_notes": r["student_notes"],
                    "include_ai_snapshot": bool(r["include_ai_snapshot"]),
                    "ai_snapshot": jload(r["ai_snapshot_json"], {}),
                    "status": r["status"],
                    "mentor_decision_note": r["mentor_decision_note"] or "",
                    "accepted_at": r["accepted_at"],
                    "mentor_feedback": r["mentor_feedback"],
                    "mentor_action_items": jload(r["mentor_action_items_json"], []),
                    "reviewed_at": r["reviewed_at"],
                    "created_at": r["created_at"],
                }
                for r in rows
            ]
            self._send_json({"bookings": bookings})
            return

        if method == "GET" and path == "/api/mentor/reviews":
            user = self._require_user()
            if not user:
                return
            if user["role"] != "mentor" or not user.get("mentor_profile_id"):
                self._send_error("Mentor access required.", 403)
                return
            conn = get_connection()
            try:
                rows = conn.execute(
                    """
                    SELECT b.*, u.full_name AS mentee_name, u.role AS mentee_role,
                           p.education_level AS mentee_edu
                    FROM bookings b
                    JOIN users u ON u.id = b.user_id
                    LEFT JOIN profiles p ON p.user_id = u.id
                    WHERE b.mentor_id = ?
                    ORDER BY CASE b.status WHEN 'pending' THEN 0 WHEN 'accepted' THEN 1 ELSE 2 END, b.created_at DESC
                    """,
                    (user["mentor_profile_id"],),
                ).fetchall()
            finally:
                conn.close()
            reviews = [
                {
                    "id": r["id"],
                    "mentee_name": r["mentee_name"],
                    "mentee_role": r["mentee_role"],
                    "mentee_edu": r["mentee_edu"] or "",
                    "slot_time": r["slot_time"],
                    "topic": r["topic"],
                    "student_notes": r["student_notes"],
                    "include_ai_snapshot": bool(r["include_ai_snapshot"]),
                    "ai_snapshot": jload(r["ai_snapshot_json"], {}) if r["include_ai_snapshot"] else {},
                    "status": r["status"],
                    "mentor_decision_note": r["mentor_decision_note"] or "",
                    "accepted_at": r["accepted_at"],
                    "mentor_feedback": r["mentor_feedback"],
                    "mentor_action_items": jload(r["mentor_action_items_json"], []),
                    "reviewed_at": r["reviewed_at"],
                    "created_at": r["created_at"],
                }
                for r in rows
            ]
            self._send_json({"reviews": reviews})
            return

        m_dec = re.match(r"^/api/mentor/reviews/(\d+)/decision$", path)
        if method == "POST" and m_dec:
            user = self._require_user()
            if not user:
                return
            if user["role"] != "mentor" or not user.get("mentor_profile_id"):
                self._send_error("Mentor access required.", 403)
                return
            booking_id = int(m_dec.group(1))
            data = self._read_json()
            decision = str(data.get("decision", "")).strip().lower()
            note = str(data.get("decision_note", "")).strip()
            if decision not in ("accept", "accepted", "decline", "declined"):
                raise ValueError("Decision must be 'accept' or 'decline'.")
            new_status = "accepted" if decision.startswith("accept") else "declined"
            now = utc_now_iso()
            conn = get_connection()
            try:
                cur = conn.execute(
                    """
                    UPDATE bookings
                    SET status = ?, mentor_decision_note = ?, accepted_at = ?
                    WHERE id = ? AND mentor_id = ?
                    """,
                    (new_status, note, now if new_status == "accepted" else None, booking_id, user["mentor_profile_id"]),
                )
                if cur.rowcount == 0:
                    self._send_error("Booking request not found.", 404)
                    return
                if new_status == "accepted":
                    conn.execute(
                        "INSERT OR IGNORE INTO call_sessions (booking_id, updated_at) VALUES (?, ?)",
                        (booking_id, now),
                    )
                conn.commit()
            finally:
                conn.close()
            self._send_json({"ok": True, "booking_id": booking_id, "status": new_status, "decision_note": note})
            return

        # ---- Built-in 1:1 Video Call Room API ----
        m_call = re.match(r"^/api/calls/(\d+)(?:/(presence|chat|notes|signal))?$", path)
        if m_call:
            user = self._require_user()
            if not user:
                return
            booking_id = int(m_call.group(1))
            sub = m_call.group(2) or ""

            conn = get_connection()
            try:
                b_row = conn.execute(
                    """
                    SELECT b.*, m.user_id AS mentor_user_id, m.full_name AS mentor_name,
                           m.title AS mentor_title, m.company AS mentor_company,
                           m.avatar_initials AS mentor_initials, m.accent_color AS mentor_color,
                           u.full_name AS mentee_name, u.role AS mentee_role
                    FROM bookings b
                    JOIN mentors m ON m.id = b.mentor_id
                    JOIN users u ON u.id = b.user_id
                    WHERE b.id = ?
                    """,
                    (booking_id,),
                ).fetchone()
                if not b_row:
                    self._send_error("Mentorship booking not found.", 404)
                    return
                is_mentee = user["id"] == b_row["user_id"]
                is_assigned_mentor = user["id"] == b_row["mentor_user_id"]
                if not (is_mentee or is_assigned_mentor):
                    self._send_error("You do not have permission to access this video room.", 403)
                    return
                if b_row["status"] not in ("accepted", "reviewed", "completed"):
                    self._send_error(
                        "The mentor must accept this booking slot before the 1:1 video call can begin.",
                        403,
                    )
                    return

                now = utc_now_iso()
                conn.execute(
                    "INSERT OR IGNORE INTO call_sessions (booking_id, updated_at) VALUES (?, ?)",
                    (booking_id, now),
                )

                if method == "GET" and sub == "":
                    after_sig = int(qget("after_signal", "0") or "0")
                    cs = conn.execute("SELECT * FROM call_sessions WHERE booking_id = ?", (booking_id,)).fetchone()
                    msgs = [
                        dict(r)
                        for r in conn.execute(
                            "SELECT id, sender_id, sender_name, sender_role, message, created_at FROM call_messages WHERE booking_id = ? ORDER BY id ASC LIMIT 200",
                            (booking_id,),
                        ).fetchall()
                    ]
                    sigs = [
                        {
                            "id": r["id"],
                            "sender_id": r["sender_id"],
                            "signal_type": r["signal_type"],
                            "payload": jload(r["payload_json"], {}),
                            "created_at": r["created_at"],
                        }
                        for r in conn.execute(
                            "SELECT id, sender_id, signal_type, payload_json, created_at FROM call_signals WHERE booking_id = ? AND id > ? AND sender_id != ? ORDER BY id ASC LIMIT 60",
                            (booking_id, after_sig, user["id"]),
                        ).fetchall()
                    ]
                    conn.commit()
                    self._send_json(
                        {
                            "call": {
                                "booking_id": booking_id,
                                "topic": b_row["topic"],
                                "slot_time": b_row["slot_time"],
                                "status": b_row["status"],
                                "viewer_role": "mentor" if is_assigned_mentor else "mentee",
                                "mentor_name": b_row["mentor_name"],
                                "mentor_title": b_row["mentor_title"],
                                "mentor_initials": b_row["mentor_initials"],
                                "mentor_color": b_row["mentor_color"],
                                "mentee_name": b_row["mentee_name"],
                                "mentee_role": b_row["mentee_role"],
                                "include_ai_snapshot": bool(b_row["include_ai_snapshot"]),
                                "ai_snapshot": jload(b_row["ai_snapshot_json"], {}) if b_row["include_ai_snapshot"] else {},
                                "mentor_joined": bool(cs["mentor_joined"]),
                                "mentee_joined": bool(cs["mentee_joined"]),
                                "started_at": cs["started_at"],
                                "shared_notes": cs["shared_notes"] or "",
                                "messages": msgs,
                                "signals": sigs,
                            }
                        }
                    )
                    return

                if method == "POST" and sub == "presence":
                    data = self._read_json()
                    joined = 1 if data.get("joined", True) else 0
                    if is_assigned_mentor:
                        conn.execute(
                            "UPDATE call_sessions SET mentor_joined = ?, mentor_last_seen = ?, started_at = COALESCE(started_at, ?), updated_at = ? WHERE booking_id = ?",
                            (joined, now, now if joined else None, now, booking_id),
                        )
                    else:
                        conn.execute(
                            "UPDATE call_sessions SET mentee_joined = ?, mentee_last_seen = ?, started_at = COALESCE(started_at, ?), updated_at = ? WHERE booking_id = ?",
                            (joined, now, now if joined else None, now, booking_id),
                        )
                    conn.commit()
                    self._send_json({"ok": True, "joined": bool(joined)})
                    return

                if method == "POST" and sub == "chat":
                    data = self._read_json()
                    text = str(data.get("message", "")).strip()
                    if not text:
                        raise ValueError("Message cannot be empty.")
                    cur = conn.execute(
                        "INSERT INTO call_messages (booking_id, sender_id, sender_name, sender_role, message, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                        (booking_id, user["id"], user["full_name"], "mentor" if is_assigned_mentor else "mentee", text[:1000], now),
                    )
                    conn.commit()
                    self._send_json(
                        {
                            "message": {
                                "id": cur.lastrowid,
                                "sender_id": user["id"],
                                "sender_name": user["full_name"],
                                "sender_role": "mentor" if is_assigned_mentor else "mentee",
                                "message": text[:1000],
                                "created_at": now,
                            }
                        },
                        status=201,
                    )
                    return

                if method == "PUT" and sub == "notes":
                    data = self._read_json()
                    notes = str(data.get("shared_notes", ""))
                    conn.execute(
                        "UPDATE call_sessions SET shared_notes = ?, updated_at = ? WHERE booking_id = ?",
                        (notes[:8000], now, booking_id),
                    )
                    conn.commit()
                    self._send_json({"ok": True})
                    return

                if method == "POST" and sub == "signal":
                    data = self._read_json()
                    sig_type = str(data.get("signal_type", "")).strip()
                    sig_payload = data.get("payload", {})
                    if not sig_type:
                        raise ValueError("signal_type is required.")
                    cur = conn.execute(
                        "INSERT INTO call_signals (booking_id, sender_id, signal_type, payload_json, created_at) VALUES (?, ?, ?, ?, ?)",
                        (booking_id, user["id"], sig_type, jdump(sig_payload), now),
                    )
                    conn.commit()
                    self._send_json({"ok": True, "id": cur.lastrowid}, status=201)
                    return
            finally:
                conn.close()
            self._send_error("Unsupported call endpoint.", 405)
            return

        m_rev = re.match(r"^/api/mentor/reviews/(\d+)$", path)
        if method == "POST" and m_rev:
            user = self._require_user()
            if not user:
                return
            if user["role"] != "mentor" or not user.get("mentor_profile_id"):
                self._send_error("Mentor access required.", 403)
                return
            booking_id = int(m_rev.group(1))
            data = self._read_json()
            feedback = str(data.get("mentor_feedback", "")).strip()
            raw_items = data.get("mentor_action_items", [])
            if isinstance(raw_items, str):
                action_items = [ln.strip(" -•") for ln in raw_items.splitlines() if ln.strip()]
            elif isinstance(raw_items, list):
                action_items = [str(x).strip() for x in raw_items if str(x).strip()]
            else:
                action_items = []
            new_status = str(data.get("status", "reviewed")).strip().lower()
            if new_status not in ("reviewed", "completed"):
                new_status = "reviewed"
            if not feedback:
                raise ValueError("Please write personalized mentor guidance before submitting.")

            conn = get_connection()
            try:
                now = utc_now_iso()
                cur = conn.execute(
                    """
                    UPDATE bookings
                    SET mentor_feedback = ?, mentor_action_items_json = ?, status = ?, reviewed_at = ?
                    WHERE id = ? AND mentor_id = ?
                    """,
                    (feedback, jdump(action_items), new_status, now, booking_id, user["mentor_profile_id"]),
                )
                conn.commit()
                if cur.rowcount == 0:
                    self._send_error("Review request not found.", 404)
                    return
            finally:
                conn.close()
            self._send_json({"ok": True, "booking_id": booking_id, "status": new_status, "reviewed_at": now})
            return

        self._send_error(f"Unknown API endpoint: {method} {path}", 404)


def run_server(host: str | None = None, port: int | None = None) -> None:
    init_db()
    seed_database(force=False)
    bind_host = host or os.environ.get("HOST", "127.0.0.1")
    bind_port = int(port or os.environ.get("PORT", "8080"))
    httpd = ThreadingHTTPServer((bind_host, bind_port), GGGHandler)
    print(f"Get Good Guide server running at http://{bind_host}:{bind_port}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Get Good Guide server.")
    finally:
        httpd.server_close()
