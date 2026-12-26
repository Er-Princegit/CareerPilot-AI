# Testing Checklist — CareerPilot AI

## Automated Integration Suite (`python3 -m unittest discover -s tests -v`)
- [x] Landing page renders (`HTTP 200`).
- [x] All 7 protected dashboard views redirect unauthenticated visitors to `/auth/login`.
- [x] Unauthenticated `/api/dashboard` returns `HTTP 401`.
- [x] Registration hashes password (`pbkdf2:sha256:600000`), enforces strong password & unique email, creates `student_profiles` row.
- [x] Login rejects wrong password and succeeds with valid credentials; logout requires CSRF token.
- [x] CSRF token enforced (`HTTP 403`) on JSON API mutations.
- [x] Applications CRUD (`POST`, `PUT`, `DELETE`), search, status/type filtering, CSV export, and SQL injection string safety.
- [x] Cross-user isolation verified: User B receives `HTTP 404` when attempting to edit/delete User A's application.
- [x] Spoofed PDF lacking `%PDF-` header is rejected (`HTTP 400`).
- [x] Valid minimal PDF text extraction, JD match scoring, missing-skill detection, honest `rule-based-fallback` mode badge, secure PDF download, and analysis deletion all pass.
- [x] Interview question generation (`Technical`, `Job Description`), bookmark toggling, and mock session logging pass.
- [x] Skills CRUD, case-insensitive duplicate guard (`HTTP 409`), learning progress logging, recommendations generation, sample data loader, analytics aggregations, and profile updates pass.

## Frontend & Visual QA
- [x] All 7 JS modules pass `node --check`.
- [x] Landing page, dark-mode dashboard, light-mode dashboard, split-screen login, and analytics charts (offline Canvas fallback) visually inspected via headless Chrome screenshots.
- [x] Discovered & fixed macOS LibreSSL `hashlib.scrypt` compatibility issue by explicitly specifying `pbkdf2:sha256:600000`.
- [x] Discovered & fixed chart label truncation on offline fallback bar charts (`JavaScript`, `Machine Learning`).
