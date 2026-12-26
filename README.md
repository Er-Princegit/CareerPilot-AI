# CareerPilot AI

**Your AI-Powered Career and Placement Companion.**

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Flask](https://img.shields.io/badge/Flask-3.x-000000?logo=flask&logoColor=white)](https://flask.palletsprojects.com/)
[![MySQL](https://img.shields.io/badge/MySQL-8.0%2B%20%7C%209.x-4479A1?logo=mysql&logoColor=white)](https://www.mysql.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

CareerPilot AI is a full-stack career management and campus placement preparation platform built for college engineering students. It unifies job & internship tracking, PDF resume analysis, job-description skill matching, AI interview question generation, skill-gap tracking, and placement analytics inside one secure, responsive SaaS workspace.

> **Honest AI & Data Design:** Configure any OpenAI, Google Gemini, or OpenAI-compatible LLM API via `.env`. When no API key is configured—or when an upstream provider call fails—CareerPilot AI **transparently falls back** to a deterministic local NLP/taxonomy engine and clearly labels every output (`Fallback Mode (Local NLP)` vs `Live AI`). It never claims live AI ran when it did not, and never pre-populates fake user statistics automatically.

---

## Screenshots

### Landing Page
![CareerPilot AI Landing Page](docs/screenshots/landing-page.png)

### Student Dashboard (Dark & Light Mode)
![CareerPilot AI Student Dashboard — Dark Mode](docs/screenshots/dashboard-overview.png)
![CareerPilot AI Student Dashboard — Light Mode](docs/screenshots/dashboard-light.png)

### Placement Analytics & Authentication
![CareerPilot AI Placement Analytics](docs/screenshots/analytics-charts.png)
![CareerPilot AI Sign In](docs/screenshots/auth-login.png)

---

## Problem Statement

Engineering students preparing for internships and campus placements typically juggle spreadsheets for applications, scattered PDF resumes, random interview question tabs, and ad-hoc study notes—making it hard to spot skill gaps, track interview schedules, or measure preparation momentum over time.

**CareerPilot AI** solves this by centralizing the entire placement workflow into one authenticated, relational, analytics-driven platform.

---

## Key Features

- **Authentication & Security:** Student registration, login/logout, OWASP-grade PBKDF2-SHA256 password hashing (600,000 iterations), `HttpOnly` + `SameSite=Lax` sessions, per-session CSRF protection on all mutations, parameterized SQL queries, and strict per-user row isolation.
- **Student Dashboard:** Live KPI cards (`Total`, `Applied`, `Shortlisted`, `Selected`, `Rejected`), upcoming interview schedule, average skill readiness bar, 7-day study hours, recent activity feed, and an optional one-click **Load Sample Data** button for demo exploration.
- **Job & Internship Tracker:** Full CRUD modal (`company`, `role`, `type`, `location`, `application date`, `status`, `interview date`, `job URL`, `job description`, `notes`), live search, status/type filtering, and CSV export.
- **AI Resume Analyzer:** Drag-and-drop PDF upload with `%PDF-` magic-byte validation (`5 MB` cap), `pypdf` primary extraction with a pure-Python FlateDecode fallback parser, technical skill extraction, JD match comparison, explainable match score breakdown, missing-skill flags, actionable improvement suggestions, and saved analysis history.
- **AI Interview Preparation Studio:** Generate categorized questions (`Technical`, `HR`, `System Design`, `Job Description`) by difficulty (`Easy`, `Medium`, `Hard`) with collapsible model answers, bookmark/save toggles, filtering, and a mock interview session logger feeding analytics.
- **Skill Development Tracker:** Track technical skills across 7 categories with live progress sliders, log daily study hours (`learning_progress`), and receive automated recommendations cross-referenced against your latest resume/JD skill gaps.
- **Placement Analytics:** Four interactive visualizations (`Application Status Breakdown`, `Weekly Preparation Hours`, `Skill Proficiency vs. Target`, `Interview Performance History`) powered by **Chart.js** with a built-in HTML5 Canvas fallback renderer for offline use.
- **Profile & Resume Management:** Maintain college, degree, branch, graduation year, CGPA, target roles, career interests, bio, GitHub/LinkedIn links, and upload/download your default PDF resume securely.
- **Modern Responsive UI/UX:** Dark & light mode (persisted via `localStorage`), responsive collapsible sidebar, mobile drawer, loading spinners, empty states, toast notifications, and accessible modal dialogs.

---

## Technology Stack

| Layer | Technologies |
| --- | --- |
| **Backend** | Python 3.9+, Flask 3, Flask Blueprints, RESTful JSON API |
| **Database** | MySQL 8+/9+ (`PyMySQL`) with full relational schema (`migrations/schema_mysql.sql`) + zero-config SQLite fallback (`migrations/schema_sqlite.sql`) |
| **Frontend** | HTML5, CSS3 (custom design system + Dark/Light theme tokens), Vanilla JavaScript, Chart.js (with local Canvas fallback) |
| **AI & NLP** | Configurable LLM API (`OpenAI`, `Gemini`, or OpenAI-compatible) + deterministic taxonomy & keyword matching fallback |
| **PDF Parsing** | `pypdf` + pure-Python `zlib`/stream parser fallback |
| **Security** | Werkzeug `pbkdf2:sha256:600000`, constant-time CSRF tokens, `secure_filename` + UUID storage, `%PDF-` magic-byte checks, security response headers |
| **Testing** | Python `unittest` / `pytest` integration tests (`tests/`) + JS syntax checks |

---

## Project Structure

```text
CareerPilot-AI/
├── app/
│   ├── __init__.py                 # Flask app factory & security headers
│   ├── models/
│   │   └── schemas.py              # Domain enums & validation helpers
│   ├── routes/
│   │   ├── auth.py                 # Register, login, logout Blueprint
│   │   ├── main.py                 # Landing, dashboard views, secure resume download
│   │   └── api.py                  # Full RESTful JSON API Blueprint
│   ├── services/
│   │   ├── db.py                   # Dual MySQL / SQLite parameterized adapter
│   │   ├── security.py             # CSRF, auth decorators, upload guards
│   │   ├── pdf_service.py          # PDF text extraction (pypdf + fallback)
│   │   ├── ai_service.py           # Configurable LLM + honest rule-based engine
│   │   └── sample_data.py          # Optional user-triggered sample data loader
│   ├── templates/                  # Jinja2 templates (landing, auth, 7 dashboard views)
│   └── static/                     # CSS design system, 7 modular JS files, SVG brand marks
├── migrations/
│   ├── schema_mysql.sql            # 9-table MySQL InnoDB schema (FKs, checks, indexes)
│   └── schema_sqlite.sql           # Matching SQLite schema for instant local run
├── tests/                          # Automated integration & security test suite
├── docs/                           # Architecture, DB schema, API, install, QA, screenshots
├── config.py
├── requirements.txt
├── render.yaml                     # Render Blueprint deployment config
├── Procfile                        # Production Gunicorn start command
├── .env.example
├── run.py
├── LICENSE
└── README.md
```

---

## Quick Start (Local Setup)

```bash
git clone https://github.com/Er-Princegit/CareerPilot-AI.git
cd CareerPilot-AI

python3 -m venv .venv
source .venv/bin/activate      # On Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
python3 run.py
```

Open **`http://127.0.0.1:5050`** in your browser, create your student account, and optionally click **Load Sample Data** on the dashboard to explore populated charts immediately.

### Using MySQL (Recommended for Production / Interviews)
1. Ensure MySQL 8+/9+ is running locally.
2. Import the schema (also auto-applied on app startup when `DB_ENGINE=mysql`):
   ```bash
   mysql -u root -p < migrations/schema_mysql.sql
   ```
3. Set in `.env`:
   ```env
   DB_ENGINE=mysql
   MYSQL_HOST=127.0.0.1
   MYSQL_PORT=3306
   MYSQL_USER=root
   MYSQL_PASSWORD=your_password
   MYSQL_DATABASE=careerpilot_ai
   ```

### Configuring Live AI (Optional)
```env
AI_PROVIDER=openai        # or gemini | custom | auto | none
AI_API_KEY=your_api_key
AI_MODEL=                 # optional override (e.g., gpt-4o-mini or gemini-2.0-flash)
AI_BASE_URL=              # optional for OpenAI-compatible gateways
```
> Leave `AI_API_KEY` empty to run safely in transparent **Local Rule-Based Fallback Mode**. Never commit `.env` or real API keys.

---

## Deploying to Render

This repository ships ready-to-use [`render.yaml`](render.yaml) and [`Procfile`](Procfile) configs with `gunicorn` in `requirements.txt`.

1. Push/connect `https://github.com/Er-Princegit/CareerPilot-AI` in Render (**New → Blueprint**).
2. Render automatically configures `PYTHON_VERSION=3.12.7`, `FLASK_ENV=production`, `SECRET_KEY` (auto-generated), `SESSION_COOKIE_SECURE=true`, and `gunicorn run:app --bind 0.0.0.0:$PORT --workers 2 --timeout 60`.
3. For persistent data across redeploys, set `DB_ENGINE=mysql` and provide your managed MySQL `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, and `MYSQL_DATABASE` environment variables in Render (free-tier SQLite storage is ephemeral).
4. Optionally add `AI_PROVIDER=gemini` (or `openai`) and `AI_API_KEY` in Render Environment settings to enable live LLM analysis.

---

## Verified Test Status

- **Live HTTP E2E Audit (`http://127.0.0.1:5050`):** **35 / 35 checks passed** covering registration, login/logout, session invalidation, security headers, CSRF enforcement, all 7 dashboard pages, applications CRUD/search/filter/CSV, SQL injection safety, spoofed PDF rejection, PDF upload/parsing/download, interview Q&A generation/bookmarking/sessions, skills CRUD/study logs/recommendations, analytics aggregation, profile updates, and cross-user isolation (SQLite engine + rule-based fallback mode).
- **Automated Unit/Integration Suite (`python3 -m unittest discover -s tests -v`):** **8 / 8 tests passed**.
- **Desktop & Mobile Visual Checks:** Verified landing, login, dark/light dashboard, analytics charts (offline Canvas fallback), and `360px`/`390px` mobile layouts (fixed `.card` grid `min-width: 0` overflow and balanced 5th KPI card on mobile).
- **Pending Live Environment Tests (not executed locally):**
  - Live **MySQL** runtime test (`mysqld` was stopped and `PyMySQL` not installed in the audit Python environment; MySQL date/decimal JSON normalization and comment-safe DDL init were audited and patched).
  - Live **Gemini / OpenAI** API test (no API key was configured in the local environment; `GOOGLE_API_KEY` support was added alongside `AI_API_KEY`/`GEMINI_API_KEY`/`OPENAI_API_KEY`).

---

## Running Automated Tests

```bash
python3 -m unittest discover -s tests -v
```
*(Or with `pytest`: `pytest -v`)*

Current test coverage verifies:
- Protected route redirects & authentication lifecycle (register, duplicate check, weak password guard, login, logout, CSRF enforcement)
- Applications CRUD, filtering, search, CSV export, SQL injection resistance, and cross-user isolation
- Spoofed PDF rejection (`%PDF-` check), valid PDF parsing, explainable resume scoring, fallback mode labeling, secure resume download, and analysis deletion
- Interview question generation (`Technical`, `JD`), bookmarking, mock session logging, skills CRUD, duplicate guard, learning progress logs, analytics aggregation, and profile updates

---

## Documentation

- [Architecture Overview](docs/architecture.md)
- [Database Schema & ER Diagram](docs/database-schema.md)
- [REST API Documentation](docs/api-documentation.md)
- [Installation Guide](docs/installation-guide.md)
- [Testing Checklist](docs/testing-checklist.md)

---

## Future Improvements

- Email/calendar reminders for upcoming interviews and OA deadlines
- Background job queue (Celery/Redis) for high-volume PDF parsing & LLM requests
- Docker & `docker-compose.yml` pairing Flask, Gunicorn, and MySQL for one-command deployment
- OAuth sign-in (GitHub / Google) and password-reset email workflow
- Multi-resume versioning with side-by-side diff scoring

---

## Author & License

Developed by **Prince Kumar** — B.Tech Computer Science & Engineering  
GitHub: [@Er-Princegit](https://github.com/Er-Princegit)

Licensed under the [MIT License](LICENSE).
