# Architecture Overview — CareerPilot AI

CareerPilot AI follows a clean, modular **3-tier Flask Blueprint architecture** designed for maintainability, testability, and security.

```mermaid
flowchart LR
  Browser["Browser (HTML5 / CSS3 / Vanilla JS / Chart.js)"] -->|HTTPS + CSRF Token| Flask["Flask App Factory (app/__init__.py)"]
  Flask --> AuthBP["auth Blueprint (/auth/*)"]
  Flask --> MainBP["main Blueprint (/, /dashboard, ...)"]
  Flask --> ApiBP["api Blueprint (/api/*)"]
  AuthBP --> DB["Database Adapter (app/services/db.py)"]
  MainBP --> Sec["Security Service (CSRF, Auth, File Guard)"]
  ApiBP --> PDF["PDF Parser (pypdf + FlateDecode fallback)"]
  ApiBP --> AI["AI Service (OpenAI / Gemini / Local NLP Fallback)"]
  ApiBP --> DB
  DB --> MySQL["MySQL 8+/9+ (PyMySQL)"]
  DB --> SQLite["SQLite (Zero-Config Local Mode)"]
  AI -. Optional env config .-> LLM["External LLM API"]
```

## Layers & Responsibilities

1. **Presentation Layer (`app/templates/`, `app/static/`):**
   - Server-rendered Jinja2 layout shell (`base.html`, `dashboard/layout.html`) providing zero-flicker dark/light theme persistence and CSRF meta injection.
   - Modular page-specific vanilla JavaScript controllers (`applications.js`, `resume.js`, `interviews.js`, `skills.js`, `charts.js`, `profile.js`).
   - Built-in HTML5 Canvas fallback inside `charts.js` ensures charts remain readable even when Chart.js CDN is unreachable.

2. **Routing Layer (`app/routes/`):**
   - `auth.py`: Registration, login, logout, session regeneration, flash feedback.
   - `main.py`: Public landing page, login-protected dashboard views, secure authenticated PDF download.
   - `api.py`: Complete RESTful JSON API with strict HTTP status codes (`200`, `201`, `400`, `401`, `403`, `404`, `409`, `413`).

3. **Service Layer (`app/services/`):**
   - `db.py`: Unified parameterized SQL helper (`?` auto-adapted to `%s` for MySQL), request-scoped connection teardown, schema auto-initialization.
   - `security.py`: Constant-time CSRF verification, `@login_required` / `@api_login_required`, `%PDF-` magic-byte upload validation, path-traversal-safe storage resolver.
   - `pdf_service.py`: Uses `pypdf` when installed; falls back cleanly to a pure-Python PDF stream parser.
   - `ai_service.py`: Configurable OpenAI / Gemini / custom LLM client with strict timeouts and transparent deterministic fallback (`rule-based-fallback`).
   - `sample_data.py`: Optional, user-triggered sample dataset loader for demo exploration.

4. **Data & Validation Layer (`app/models/schemas.py`, `migrations/`):**
   - Centralized enums and input validators (email, URL, date, datetime, numeric ranges, text truncation).
   - Identical 9-table relational schemas for MySQL (`schema_mysql.sql`) and SQLite (`schema_sqlite.sql`).

## Security Design Choices

- **SQL Injection Prevention:** 100% parameterized queries; no string concatenation of user inputs into SQL.
- **Authorization / IDOR Protection:** `user_id` is always read from the server-side session (`session["user_id"]`) and enforced in every `WHERE` clause (`WHERE id = ? AND user_id = ?`).
- **CSRF Defense:** Per-session random token verified with `hmac.compare_digest` on every mutating HTML form and JSON API call.
- **Upload Safety:** Extension check (`.pdf`), `5 MB` cap (`MAX_CONTENT_LENGTH`), `%PDF-` magic header check, UUID-prefixed filenames stored outside `static/`.
- **Response Headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`.
