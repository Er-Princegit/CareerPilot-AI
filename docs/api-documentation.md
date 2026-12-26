# REST API Documentation — CareerPilot AI

All `/api/*` endpoints require an authenticated session cookie (HTTP `401` otherwise).  
All state-changing requests (`POST`, `PUT`, `PATCH`, `DELETE`) require the `X-CSRF-Token` header matching the active session token (HTTP `403` otherwise).

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/status` | Returns active AI provider status (`ai-live` vs `rule-based-fallback`) and DB engine |
| `GET` | `/api/dashboard` | KPI counts, upcoming interviews, skill readiness average, 7-day hours, recent activity |
| `GET` | `/api/applications` | List applications (`?search=`, `?status=`, `?type=`) |
| `POST` | `/api/applications` | Create a new job/internship application |
| `PUT` / `PATCH` | `/api/applications/<id>` | Update an owned application |
| `DELETE` | `/api/applications/<id>` | Delete an owned application |
| `GET` | `/api/applications/export` | Download owned applications as CSV |
| `GET` | `/api/resume/analyses` | List saved resume analyses |
| `POST` | `/api/resume/analyze` | `multipart/form-data` PDF upload (or pasted/saved text) + optional JD matching |
| `DELETE` | `/api/resume/analyses/<id>` | Delete a saved analysis |
| `GET` | `/api/interviews/questions` | List questions (`?category=`, `?difficulty=`, `?saved=true`) |
| `POST` | `/api/interviews/generate` | Generate Technical, HR, System Design, or JD-tailored questions |
| `PATCH` | `/api/interviews/questions/<id>/save` | Toggle question bookmark (`is_saved`) |
| `DELETE` | `/api/interviews/questions/<id>` | Delete a question |
| `GET` / `POST` | `/api/interviews/sessions` | List or record mock interview practice sessions |
| `DELETE` | `/api/interviews/sessions/<id>` | Delete a practice session |
| `GET` / `POST` | `/api/skills` | List skills + learning logs + recommendations, or add a new skill |
| `PUT` / `PATCH` | `/api/skills/<id>` | Update skill progress, target, category, or priority |
| `DELETE` | `/api/skills/<id>` | Remove a skill |
| `POST` | `/api/skills/progress` | Log study hours (`learning_progress`) |
| `GET` | `/api/analytics` | Aggregated datasets for all 4 analytics charts |
| `GET` / `PUT` | `/api/profile` | Read or update student profile details |
| `POST` | `/api/profile/resume` | Upload/replace default PDF resume |
| `POST` | `/api/sample-data` | Optional one-click sample dataset loader (only when account has 0 applications) |
