# Get Good Guide

**Get Good Guide** is a full-stack, mobile-friendly web application that unites **education guidance, graduate job readiness, scam-free job matching, and optional human mentorship** across every field of study—with transparent reasoning behind every recommendation and a clear disclaimer that results are *guidance, not guarantees*.

---

## Key Features (4-Stage Architecture)

**Users → Input → AI Modules → Output**

1. **Authentication, Profiles & Multi-Language (i18n)**
   - Role-based signup, login, and profile management for **Students** and **Unemployed Graduates / Job Seekers** (plus **Mentor** accounts).
   - Salted PBKDF2-HMAC-SHA256 password hashing (180,000 iterations), DB-backed `HttpOnly` sessions, and strict per-user data isolation.
   - Clean i18n architecture supporting **English (`en`)**, **Español (`es`)**, and **हिन्दी (`hi`)**.

2. **A. Student Guidance Module**
   - Interactive 3-part assessment quiz (**Interests, Personality, Abilities/Talents**).
   - Explainable Career & Course Recommendation Engine ranking careers across 5 domains: Engineering & CS, Business & Finance, Healthcare & Life Sciences, Design & Creative Media, and Arts & Humanities.
   - Every career displays clear **"Why this is recommended"** reasoning referencing trait scores, recommended degree paths, subjects, courses, and a persistent checkable **Action Plan** (admissions, certifications, next steps).

3. **B. Graduate Job Readiness Module**
   - Target role selector + real **PDF / DOCX / TXT** resume file upload (plus paste-text fallback).
   - Zero-dependency pure-Python document parser extracts text safely (up to 5 MB).
   - **ATS Resume Scorer** evaluates 5 transparent pillars (Keywords & Role Alignment, Structure & Sections, Quantified Impact & Action Verbs, Formatting & Readability, Contact & Length) with strengths, weaknesses, missing keywords, and improvement actions.
   - **Skill-Gap Analyzer** visually compares matched vs. missing skills and maps every missing skill to specific **courses** and **portfolio projects**.

4. **C. Safer Job Search Module**
   - Verified jobs and internships linked directly to the user's recommended careers and target role.
   - **8-Point Scam Filter** automatically flags suspicious postings (domain authenticity, corporate recruiter email, upfront fee checks, unrealistic compensation, urgency tactics, off-platform redirects, interview process, verified registry).
   - Includes a **Live Job Scam Checker** modal to scan any external job post or message.

5. **D. Optional Human Mentor Support & Review Portal**
   - Browse and filter field mentors by domain and language.
   - Book optional sessions and opt in/out of attaching your AI snapshot (assessment, skill gap, ATS score).
   - Dedicated **Mentor Review Queue** where mentors inspect shared AI snapshots and submit personalized human guidance and action items.

---

## Running Locally

Requires **Python 3.10+** (zero third-party runtime dependencies required).

```bash
cd get-good-guide
python server.py
```

Open `http://127.0.0.1:8080` in your browser.

> **Database**: SQLite is automatically created and seeded with pilot-ready demo data at `data/get_good_guide.db` on first startup.

---

## Demo Accounts (Password: `DemoPass123!`)

| Role | Email | What's Pre-Seeded |
|---|---|---|
| **Student** | `student@getgoodguide.org` | Completed assessment, ranked careers, action plan, mentor feedback |
| **Graduate / Job Seeker** | `graduate@getgoodguide.org` | Uploaded resume, ATS score card, skill-gap plan, pending mentor review |
| **Mentor** | `mentor.priya@getgoodguide.org` | Mentor Review Queue with pending + completed mentee requests |

---

## Project Structure

```text
get-good-guide/
├── server.py               # Entry point
├── Dockerfile              # Cloud-ready container setup
├── requirements.txt        # Zero-dep note + optional Postgres/gunicorn path
├── backend/
│   ├── db.py               # Normalized SQLite schema & helpers
│   ├── auth.py             # PBKDF2 hashing & session tokens
│   ├── doc_parser.py       # Pure-Python PDF / DOCX / TXT extractor
│   ├── ai_engine.py        # Explainable career, skill-gap, ATS & scam engines
│   ├── seed.py             # Pilot seed data across 5+ fields
│   └── app.py              # REST API router & static SPA server
└── frontend/
    ├── index.html          # SPA entry
    ├── css/styles.css      # Clean white + deep crimson (#8B0000) responsive theme
    └── js/
        ├── app.js          # Router, shell, mobile nav, modals, toasts
        ├── i18n.js         # English, Spanish & Hindi translations
        ├── api.js          # Auth-aware fetch wrapper
        ├── charts.js       # SVG gauges, bars & crisp inline icons
        └── views/          # landing, auth, dashboard, guidance, readiness, jobs, mentors, profile
```
