# Database Schema Documentation — CareerPilot AI

CareerPilot AI uses a normalized **9-table relational database** defined identically in:
- [`migrations/schema_mysql.sql`](../migrations/schema_mysql.sql) (MySQL 8.0+ / 9.x, `InnoDB`, `utf8mb4`)
- [`migrations/schema_sqlite.sql`](../migrations/schema_sqlite.sql) (SQLite local zero-config mode with `PRAGMA foreign_keys = ON`)

## Entity Relationship Diagram

```mermaid
erDiagram
  users ||--|| student_profiles : "has profile"
  users ||--o{ applications : "tracks"
  users ||--o{ skills : "develops"
  users ||--o{ learning_progress : "logs"
  skills ||--o{ learning_progress : "categorizes"
  users ||--o{ resume_analyses : "runs"
  users ||--o{ interview_questions : "generates"
  users ||--o{ interview_sessions : "records"
  users ||--o{ activity_logs : "produces"
```

## Table Summary

| Table | Purpose | Key Constraints & Indexes |
| --- | --- | --- |
| `users` | Auth credentials & role | `UNIQUE(email)`, `idx_users_email` |
| `student_profiles` | 1:1 academic profile, links & stored PDF metadata | `UNIQUE(user_id)`, FK `ON DELETE CASCADE`, `CHECK(cgpa BETWEEN 0 AND 10)` |
| `applications` | Job & internship pipeline | FK `user_id`, status/type `ENUM`/`CHECK`, indexes `(user_id, status)`, `(user_id, application_date)`, `(user_id, interview_date)` |
| `skills` | Tracked technical skills & targets | `UNIQUE(user_id, skill_name)`, `CHECK(progress/target_level <= 100)`, `idx_skills_user_category` |
| `learning_progress` | Study session hours log | FK `user_id` (`CASCADE`), nullable FK `skill_id` (`SET NULL`), `CHECK(hours_spent 0..24)`, `idx_progress_user_date` |
| `resume_analyses` | Resume/JD match scores, skills & suggestions JSON | FK `user_id`, `CHECK(match_score <= 100)`, `analysis_mode` enum, `idx_analyses_user_created` |
| `interview_questions` | Generated & saved Q&A bank | FK `user_id`, indexes `(user_id, category, difficulty)` and `(user_id, is_saved)` |
| `interview_sessions` | Mock interview scores & durations | FK `user_id`, `CHECK(score <= 100)`, `idx_sessions_user_date` |
| `activity_logs` | Audit / recent activity timeline | FK `user_id`, `idx_activity_user_created` |
