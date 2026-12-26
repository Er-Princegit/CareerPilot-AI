"""Optional user-triggered sample data loader for exploring CareerPilot AI charts.

Never auto-injected into real accounts; only inserted when the user explicitly
clicks "Load Sample Data" from the dashboard or profile page.
"""

from __future__ import annotations

from datetime import date, timedelta

from app.services.db import execute, log_activity, query_one


def load_sample_data_for_user(user_id: int) -> dict[str, int]:
    """Insert clearly labeled sample applications, skills, study logs, and mock sessions."""
    existing = query_one("SELECT COUNT(*) AS cnt FROM applications WHERE user_id = ?", (user_id,))
    if existing and existing["cnt"] > 0:
        return {"skipped": 1, "applications": 0, "skills": 0, "logs": 0, "sessions": 0}

    today = date.today()

    sample_apps = [
        ("Example Corp — Web Team", "Backend Engineering Intern", "Internship", "Remote", (today - timedelta(days=18)).isoformat(), "Shortlisted", (today + timedelta(days=4)).strftime("%Y-%m-%d 15:00:00"), "Python, Flask, MySQL, REST API, Git, Docker", "Sample entry: prepare Flask Blueprints & SQL indexing."),
        ("Demo Labs AI", "AI/ML Engineering Intern", "Internship", "Bengaluru / Hybrid", (today - timedelta(days=14)).isoformat(), "Interview", (today + timedelta(days=2)).strftime("%Y-%m-%d 11:30:00"), "Python, Machine Learning, NLP, Prompt Engineering, Pandas", "Sample entry: review resume project trade-offs."),
        ("Sample Cloud Systems", "Software Development Intern", "Internship", "Hyderabad", (today - timedelta(days=10)).isoformat(), "Applied", None, "C++, Java, DSA, Operating Systems, SQL", "Sample entry: awaiting OA link."),
        ("Placeholder FinTech", "Full-Stack Developer Intern", "Internship", "Remote", (today - timedelta(days=24)).isoformat(), "Selected", None, "HTML, CSS, JavaScript, Flask, MySQL, REST API", "Sample entry: mock offer status for chart demo."),
        ("Sample Analytics Co", "Junior Data Engineer", "Full-Time", "Pune", (today - timedelta(days=28)).isoformat(), "Rejected", None, "Python, SQL, PostgreSQL, Airflow, AWS", "Sample entry: follow up on feedback notes."),
    ]
    for company, role, app_type, loc, app_date, status, iv_date, jd, notes in sample_apps:
        execute(
            """INSERT INTO applications
               (user_id, company_name, job_role, application_type, location, application_date,
                status, interview_date, job_description, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, company, role, app_type, loc, app_date, status, iv_date, jd, notes),
        )

    sample_skills = [
        ("Python", "Languages", 78, 90, "High"),
        ("C++", "Languages", 68, 85, "High"),
        ("Flask", "Web Development", 72, 85, "High"),
        ("MySQL", "Databases", 65, 85, "Medium"),
        ("JavaScript", "Web Development", 60, 80, "Medium"),
        ("DSA", "CS Core", 58, 90, "High"),
        ("Machine Learning", "AI & ML", 45, 75, "Medium"),
    ]
    skill_ids: list[int] = []
    for name, cat, prog, target, prio in sample_skills:
        existing_skill = query_one(
            "SELECT id FROM skills WHERE user_id = ? AND skill_name = ?",
            (user_id, name),
        )
        if existing_skill:
            skill_ids.append(existing_skill["id"])
        else:
            sid = execute(
                """INSERT INTO skills (user_id, skill_name, category, progress, target_level, priority, notes)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                (user_id, name, cat, prog, target, prio, "Sample skill entry"),
            )
            skill_ids.append(sid)

    for offset, hrs, topic in [
        (6, 2.5, "Graphs & Shortest Paths"),
        (5, 1.5, "Flask REST APIs & CSRF"),
        (4, 3.0, "MySQL Joins & Indexing"),
        (3, 2.0, "Prompt Engineering Lab"),
        (2, 1.0, "JavaScript Fetch & DOM"),
        (1, 2.5, "Dynamic Programming Practice"),
        (0, 1.5, "Mock HR Storytelling"),
    ]:
        execute(
            """INSERT INTO learning_progress (user_id, skill_id, topic, hours_spent, resource, notes, logged_date)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (user_id, skill_ids[offset % len(skill_ids)], topic, hrs, "Self-study", "Sample log entry", (today - timedelta(days=offset)).isoformat()),
        )

    for days_ago, title, cat, q_count, score, dur in [
        (21, "Sample Technical Round 1", "Technical", 6, 58, 35),
        (14, "Sample HR Screening", "HR", 5, 70, 25),
        (7, "Sample DSA & SQL Mock", "Technical", 7, 76, 45),
        (2, "Sample Full-Stack Mock", "Mixed", 8, 84, 50),
    ]:
        execute(
            """INSERT INTO interview_sessions
               (user_id, session_title, category, questions_practiced, score, duration_minutes, notes, session_date)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (user_id, title, cat, q_count, score, dur, "Sample practice session", (today - timedelta(days=days_ago)).isoformat()),
        )

    log_activity(user_id, "sample_data", "Loaded optional sample placement dataset for demo exploration.")
    return {"skipped": 0, "applications": len(sample_apps), "skills": len(sample_skills), "logs": 7, "sessions": 4}
