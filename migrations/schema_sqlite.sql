-- =============================================================================
-- CareerPilot AI — SQLite Compatible Relational Schema (Local Zero-Config Mode)
-- Mirrors migrations/schema_mysql.sql with identical tables, FKs, constraints, and indexes.
-- =============================================================================

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  full_name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'student' CHECK (role IN ('student', 'admin')),
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);

CREATE TABLE IF NOT EXISTS student_profiles (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL UNIQUE,
  college TEXT NOT NULL DEFAULT '',
  degree TEXT NOT NULL DEFAULT 'B.Tech',
  branch TEXT NOT NULL DEFAULT 'Computer Science and Engineering',
  graduation_year INTEGER NULL,
  cgpa REAL NULL CHECK (cgpa IS NULL OR (cgpa >= 0 AND cgpa <= 10)),
  target_roles TEXT NOT NULL DEFAULT '',
  career_interests TEXT DEFAULT '',
  bio TEXT DEFAULT '',
  github_url TEXT NOT NULL DEFAULT '',
  linkedin_url TEXT NOT NULL DEFAULT '',
  resume_filename TEXT NOT NULL DEFAULT '',
  resume_stored_name TEXT NOT NULL DEFAULT '',
  resume_text TEXT DEFAULT '',
  updated_at TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS applications (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  company_name TEXT NOT NULL,
  job_role TEXT NOT NULL,
  application_type TEXT NOT NULL DEFAULT 'Internship'
    CHECK (application_type IN ('Internship', 'Full-Time', 'Apprenticeship', 'Freelance')),
  location TEXT NOT NULL DEFAULT 'Remote',
  application_date TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'Applied'
    CHECK (status IN ('Applied', 'Shortlisted', 'Interview', 'Selected', 'Rejected')),
  interview_date TEXT NULL,
  job_url TEXT NOT NULL DEFAULT '',
  job_description TEXT DEFAULT '',
  notes TEXT DEFAULT '',
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_applications_user_status ON applications(user_id, status);
CREATE INDEX IF NOT EXISTS idx_applications_user_date ON applications(user_id, application_date);
CREATE INDEX IF NOT EXISTS idx_applications_interview_date ON applications(user_id, interview_date);

CREATE TABLE IF NOT EXISTS skills (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  skill_name TEXT NOT NULL,
  category TEXT NOT NULL DEFAULT 'Languages'
    CHECK (category IN ('Languages', 'Web Development', 'Databases', 'AI & ML', 'CS Core', 'Cloud & DevOps', 'Tools')),
  progress INTEGER NOT NULL DEFAULT 0 CHECK (progress >= 0 AND progress <= 100),
  target_level INTEGER NOT NULL DEFAULT 80 CHECK (target_level >= 0 AND target_level <= 100),
  priority TEXT NOT NULL DEFAULT 'Medium' CHECK (priority IN ('High', 'Medium', 'Low')),
  notes TEXT NOT NULL DEFAULT '',
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  updated_at TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE (user_id, skill_name),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_skills_user_category ON skills(user_id, category);

CREATE TABLE IF NOT EXISTS learning_progress (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  skill_id INTEGER NULL,
  topic TEXT NOT NULL,
  hours_spent REAL NOT NULL DEFAULT 0.0 CHECK (hours_spent >= 0 AND hours_spent <= 24),
  resource TEXT NOT NULL DEFAULT '',
  notes TEXT NOT NULL DEFAULT '',
  logged_date TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  FOREIGN KEY (skill_id) REFERENCES skills(id) ON DELETE SET NULL
);
CREATE INDEX IF NOT EXISTS idx_progress_user_date ON learning_progress(user_id, logged_date);

CREATE TABLE IF NOT EXISTS resume_analyses (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  resume_filename TEXT NOT NULL,
  target_role TEXT NOT NULL DEFAULT '',
  match_score INTEGER NOT NULL CHECK (match_score >= 0 AND match_score <= 100),
  score_explanation TEXT NOT NULL,
  extracted_skills_json TEXT NOT NULL,
  matched_skills_json TEXT NOT NULL,
  missing_skills_json TEXT NOT NULL,
  suggestions_json TEXT NOT NULL,
  job_description TEXT DEFAULT '',
  resume_excerpt TEXT DEFAULT '',
  analysis_mode TEXT NOT NULL CHECK (analysis_mode IN ('ai-live', 'rule-based-fallback')),
  provider_name TEXT NOT NULL DEFAULT 'Local Fallback',
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_analyses_user_created ON resume_analyses(user_id, created_at);

CREATE TABLE IF NOT EXISTS interview_questions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  category TEXT NOT NULL DEFAULT 'Technical'
    CHECK (category IN ('Technical', 'HR', 'Job Description', 'System Design')),
  difficulty TEXT NOT NULL DEFAULT 'Medium' CHECK (difficulty IN ('Easy', 'Medium', 'Hard')),
  topic TEXT NOT NULL DEFAULT 'General',
  question_text TEXT NOT NULL,
  model_answer TEXT NOT NULL,
  is_saved INTEGER NOT NULL DEFAULT 0 CHECK (is_saved IN (0, 1)),
  analysis_mode TEXT NOT NULL DEFAULT 'rule-based-fallback'
    CHECK (analysis_mode IN ('ai-live', 'rule-based-fallback')),
  provider_name TEXT NOT NULL DEFAULT 'Local Question Bank',
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_questions_user_cat_diff ON interview_questions(user_id, category, difficulty);
CREATE INDEX IF NOT EXISTS idx_questions_user_saved ON interview_questions(user_id, is_saved);

CREATE TABLE IF NOT EXISTS interview_sessions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  session_title TEXT NOT NULL,
  category TEXT NOT NULL DEFAULT 'Technical'
    CHECK (category IN ('Technical', 'HR', 'Mixed', 'System Design')),
  questions_practiced INTEGER NOT NULL DEFAULT 0 CHECK (questions_practiced >= 0),
  score INTEGER NOT NULL DEFAULT 0 CHECK (score >= 0 AND score <= 100),
  duration_minutes INTEGER NOT NULL DEFAULT 30 CHECK (duration_minutes >= 1),
  notes TEXT DEFAULT '',
  session_date TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_sessions_user_date ON interview_sessions(user_id, session_date);

CREATE TABLE IF NOT EXISTS activity_logs (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL,
  action_type TEXT NOT NULL,
  description TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (datetime('now')),
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);
CREATE INDEX IF NOT EXISTS idx_activity_user_created ON activity_logs(user_id, created_at);
