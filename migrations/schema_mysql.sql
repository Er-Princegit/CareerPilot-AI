-- =============================================================================
-- CareerPilot AI — MySQL 8.0+ / 9.x Relational Database Schema
-- Author: Prince Kumar (Er-Princegit)
-- Engine: InnoDB | Charset: utf8mb4
-- =============================================================================

CREATE DATABASE IF NOT EXISTS careerpilot_ai
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE careerpilot_ai;

-- 1. Users (Authentication credentials)
CREATE TABLE IF NOT EXISTS users (
  id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(120) NOT NULL,
  email VARCHAR(190) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('student', 'admin') NOT NULL DEFAULT 'student',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_users_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Student Profiles (1:1 with users)
CREATE TABLE IF NOT EXISTS student_profiles (
  id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id INT UNSIGNED NOT NULL UNIQUE,
  college VARCHAR(180) NOT NULL DEFAULT '',
  degree VARCHAR(120) NOT NULL DEFAULT 'B.Tech',
  branch VARCHAR(120) NOT NULL DEFAULT 'Computer Science and Engineering',
  graduation_year SMALLINT UNSIGNED NULL,
  cgpa DECIMAL(4,2) NULL,
  target_roles VARCHAR(255) NOT NULL DEFAULT '',
  career_interests TEXT NULL,
  bio TEXT NULL,
  github_url VARCHAR(255) NOT NULL DEFAULT '',
  linkedin_url VARCHAR(255) NOT NULL DEFAULT '',
  resume_filename VARCHAR(255) NOT NULL DEFAULT '',
  resume_stored_name VARCHAR(255) NOT NULL DEFAULT '',
  resume_text LONGTEXT NULL,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_profiles_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT chk_profiles_cgpa CHECK (cgpa IS NULL OR (cgpa >= 0 AND cgpa <= 10))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Job & Internship Applications (1:N with users)
CREATE TABLE IF NOT EXISTS applications (
  id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id INT UNSIGNED NOT NULL,
  company_name VARCHAR(150) NOT NULL,
  job_role VARCHAR(150) NOT NULL,
  application_type ENUM('Internship', 'Full-Time', 'Apprenticeship', 'Freelance') NOT NULL DEFAULT 'Internship',
  location VARCHAR(120) NOT NULL DEFAULT 'Remote',
  application_date DATE NOT NULL,
  status ENUM('Applied', 'Shortlisted', 'Interview', 'Selected', 'Rejected') NOT NULL DEFAULT 'Applied',
  interview_date DATETIME NULL,
  job_url VARCHAR(300) NOT NULL DEFAULT '',
  job_description LONGTEXT NULL,
  notes TEXT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_applications_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_applications_user_status (user_id, status),
  INDEX idx_applications_user_date (user_id, application_date),
  INDEX idx_applications_interview_date (user_id, interview_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Technical Skills (1:N with users)
CREATE TABLE IF NOT EXISTS skills (
  id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id INT UNSIGNED NOT NULL,
  skill_name VARCHAR(100) NOT NULL,
  category ENUM('Languages', 'Web Development', 'Databases', 'AI & ML', 'CS Core', 'Cloud & DevOps', 'Tools') NOT NULL DEFAULT 'Languages',
  progress TINYINT UNSIGNED NOT NULL DEFAULT 0,
  target_level TINYINT UNSIGNED NOT NULL DEFAULT 80,
  priority ENUM('High', 'Medium', 'Low') NOT NULL DEFAULT 'Medium',
  notes VARCHAR(255) NOT NULL DEFAULT '',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  CONSTRAINT fk_skills_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT uq_skills_user_name UNIQUE (user_id, skill_name),
  CONSTRAINT chk_skills_progress CHECK (progress <= 100 AND target_level <= 100),
  INDEX idx_skills_user_category (user_id, category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Learning Progress Logs (1:N with users, optional N:1 with skills)
CREATE TABLE IF NOT EXISTS learning_progress (
  id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id INT UNSIGNED NOT NULL,
  skill_id INT UNSIGNED NULL,
  topic VARCHAR(180) NOT NULL,
  hours_spent DECIMAL(5,2) NOT NULL DEFAULT 0.00,
  resource VARCHAR(255) NOT NULL DEFAULT '',
  notes VARCHAR(255) NOT NULL DEFAULT '',
  logged_date DATE NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_progress_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT fk_progress_skill FOREIGN KEY (skill_id)
    REFERENCES skills(id) ON DELETE SET NULL,
  CONSTRAINT chk_progress_hours CHECK (hours_spent >= 0 AND hours_spent <= 24),
  INDEX idx_progress_user_date (user_id, logged_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Resume Analyses (1:N with users)
CREATE TABLE IF NOT EXISTS resume_analyses (
  id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id INT UNSIGNED NOT NULL,
  resume_filename VARCHAR(255) NOT NULL,
  target_role VARCHAR(150) NOT NULL DEFAULT '',
  match_score TINYINT UNSIGNED NOT NULL,
  score_explanation TEXT NOT NULL,
  extracted_skills_json JSON NOT NULL,
  matched_skills_json JSON NOT NULL,
  missing_skills_json JSON NOT NULL,
  suggestions_json JSON NOT NULL,
  job_description LONGTEXT NULL,
  resume_excerpt TEXT NULL,
  analysis_mode ENUM('ai-live', 'rule-based-fallback') NOT NULL,
  provider_name VARCHAR(80) NOT NULL DEFAULT 'Local Fallback',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_analyses_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT chk_analyses_score CHECK (match_score <= 100),
  INDEX idx_analyses_user_created (user_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Interview Questions (1:N with users)
CREATE TABLE IF NOT EXISTS interview_questions (
  id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id INT UNSIGNED NOT NULL,
  category ENUM('Technical', 'HR', 'Job Description', 'System Design') NOT NULL DEFAULT 'Technical',
  difficulty ENUM('Easy', 'Medium', 'Hard') NOT NULL DEFAULT 'Medium',
  topic VARCHAR(120) NOT NULL DEFAULT 'General',
  question_text TEXT NOT NULL,
  model_answer LONGTEXT NOT NULL,
  is_saved TINYINT(1) NOT NULL DEFAULT 0,
  analysis_mode ENUM('ai-live', 'rule-based-fallback') NOT NULL DEFAULT 'rule-based-fallback',
  provider_name VARCHAR(80) NOT NULL DEFAULT 'Local Question Bank',
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_questions_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_questions_user_cat_diff (user_id, category, difficulty),
  INDEX idx_questions_user_saved (user_id, is_saved)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Interview Sessions (Mock / Practice Performance History)
CREATE TABLE IF NOT EXISTS interview_sessions (
  id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id INT UNSIGNED NOT NULL,
  session_title VARCHAR(160) NOT NULL,
  category ENUM('Technical', 'HR', 'Mixed', 'System Design') NOT NULL DEFAULT 'Technical',
  questions_practiced SMALLINT UNSIGNED NOT NULL DEFAULT 0,
  score TINYINT UNSIGNED NOT NULL DEFAULT 0,
  duration_minutes SMALLINT UNSIGNED NOT NULL DEFAULT 30,
  notes TEXT NULL,
  session_date DATE NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_sessions_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE CASCADE,
  CONSTRAINT chk_sessions_score CHECK (score <= 100),
  INDEX idx_sessions_user_date (user_id, session_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. Activity Logs (Audit / Recent Activities Feed)
CREATE TABLE IF NOT EXISTS activity_logs (
  id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  user_id INT UNSIGNED NOT NULL,
  action_type VARCHAR(60) NOT NULL,
  description VARCHAR(255) NOT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT fk_activity_user FOREIGN KEY (user_id)
    REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_activity_user_created (user_id, created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
