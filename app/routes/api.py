"""RESTful JSON API blueprint for CareerPilot AI.

Every endpoint enforces:
  - Session authentication (`@api_login_required`)
  - CSRF validation on state-changing requests (POST / PUT / PATCH / DELETE)
  - Strict row-level ownership (`WHERE user_id = ?`) using session['user_id']
  - Parameterized SQL queries & structured input validation
"""

from __future__ import annotations

import csv
import io
import json
import uuid
from datetime import date, timedelta
from typing import Any

from flask import Blueprint, Response, current_app, jsonify, request, session

from app.models.schemas import (
    APPLICATION_STATUSES,
    APPLICATION_TYPES,
    QUESTION_CATEGORIES,
    QUESTION_DIFFICULTIES,
    SESSION_CATEGORIES,
    SKILL_CATEGORIES,
    SKILL_PRIORITIES,
    clean_text,
    validate_date,
    validate_datetime,
    validate_float_range,
    validate_int_range,
    validate_url,
)
from app.services.ai_service import (
    analyze_resume,
    generate_interview_questions,
    generate_learning_recommendations,
    get_ai_status,
)
from app.services.db import execute, log_activity, query_all, query_one
from app.services.pdf_service import extract_text_from_pdf_bytes
from app.services.sample_data import load_sample_data_for_user
from app.services.security import (
    api_login_required,
    require_csrf,
    safe_storage_path,
    validate_pdf_upload,
)

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _uid() -> int:
    return int(session["user_id"])


def _check_csrf_or_error():
    if not require_csrf():
        return jsonify({"error": "Invalid or missing CSRF token."}), 403
    return None


# -----------------------------------------------------------------------------
# System & AI Status
# -----------------------------------------------------------------------------
@api_bp.route("/status", methods=["GET"])
@api_login_required
def api_status():
    return jsonify(
        {
            "ai": get_ai_status(),
            "db_engine": current_app.config.get("DB_ENGINE", "sqlite"),
        }
    )


# -----------------------------------------------------------------------------
# Dashboard Overview
# -----------------------------------------------------------------------------
@api_bp.route("/dashboard", methods=["GET"])
@api_login_required
def dashboard_summary():
    uid = _uid()

    status_rows = query_all(
        "SELECT status, COUNT(*) AS cnt FROM applications WHERE user_id = ? GROUP BY status",
        (uid,),
    )
    counts = {s: 0 for s in APPLICATION_STATUSES}
    for row in status_rows:
        counts[row["status"]] = int(row["cnt"])
    total_apps = sum(counts.values())

    today_str = date.today().isoformat()
    upcoming = query_all(
        """SELECT id, company_name, job_role, status, interview_date, location
           FROM applications
           WHERE user_id = ? AND interview_date IS NOT NULL AND interview_date >= ?
           ORDER BY interview_date ASC
           LIMIT 5""",
        (uid, today_str),
    )

    skills_stats = query_one(
        "SELECT COUNT(*) AS cnt, COALESCE(AVG(progress), 0) AS avg_progress FROM skills WHERE user_id = ?",
        (uid,),
    ) or {"cnt": 0, "avg_progress": 0}

    saved_q = query_one(
        "SELECT COUNT(*) AS cnt FROM interview_questions WHERE user_id = ? AND is_saved = 1",
        (uid,),
    ) or {"cnt": 0}

    analyses_cnt = query_one(
        "SELECT COUNT(*) AS cnt, COALESCE(MAX(match_score), 0) AS best_score FROM resume_analyses WHERE user_id = ?",
        (uid,),
    ) or {"cnt": 0, "best_score": 0}

    week_ago = (date.today() - timedelta(days=6)).isoformat()
    weekly_hours = query_one(
        "SELECT COALESCE(SUM(hours_spent), 0) AS total_hours FROM learning_progress WHERE user_id = ? AND logged_date >= ?",
        (uid, week_ago),
    ) or {"total_hours": 0}

    activities = query_all(
        """SELECT id, action_type, description, created_at
           FROM activity_logs
           WHERE user_id = ?
           ORDER BY id DESC
           LIMIT 8""",
        (uid,),
    )

    return jsonify(
        {
            "stats": {
                "total_applications": total_apps,
                "applied": counts["Applied"],
                "shortlisted": counts["Shortlisted"],
                "interview": counts["Interview"],
                "selected": counts["Selected"],
                "rejected": counts["Rejected"],
                "skills_count": int(skills_stats["cnt"]),
                "preparation_progress": round(float(skills_stats["avg_progress"])),
                "saved_questions": int(saved_q["cnt"]),
                "resume_analyses": int(analyses_cnt["cnt"]),
                "best_match_score": int(analyses_cnt["best_score"]),
                "weekly_study_hours": round(float(weekly_hours["total_hours"]), 1),
            },
            "upcoming_interviews": upcoming,
            "recent_activities": activities,
            "ai_status": get_ai_status(),
        }
    )


# -----------------------------------------------------------------------------
# Applications CRUD, Filtering & CSV Export
# -----------------------------------------------------------------------------
@api_bp.route("/applications", methods=["GET"])
@api_login_required
def list_applications():
    uid = _uid()
    search = clean_text(request.args.get("search"), 120)
    status = clean_text(request.args.get("status"), 30)
    app_type = clean_text(request.args.get("type"), 30)

    sql = """SELECT id, company_name, job_role, application_type, location,
                    application_date, status, interview_date, job_url,
                    job_description, notes, created_at, updated_at
             FROM applications
             WHERE user_id = ?"""
    params: list[Any] = [uid]

    if status in APPLICATION_STATUSES:
        sql += " AND status = ?"
        params.append(status)
    if app_type in APPLICATION_TYPES:
        sql += " AND application_type = ?"
        params.append(app_type)
    if search:
        like = f"%{search}%"
        sql += " AND (company_name LIKE ? OR job_role LIKE ? OR location LIKE ? OR notes LIKE ?)"
        params.extend([like, like, like, like])

    sql += " ORDER BY application_date DESC, id DESC"
    return jsonify({"applications": query_all(sql, params)})


@api_bp.route("/applications", methods=["POST"])
@api_login_required
def create_application():
    err = _check_csrf_or_error()
    if err:
        return err

    data = request.get_json(silent=True) or {}
    company = clean_text(data.get("company_name"), 150)
    role = clean_text(data.get("job_role"), 150)
    app_type = clean_text(data.get("application_type") or "Internship", 30)
    location = clean_text(data.get("location") or "Remote", 120)
    status = clean_text(data.get("status") or "Applied", 30)
    job_url = clean_text(data.get("job_url"), 300)
    job_desc = clean_text(data.get("job_description"), 8000)
    notes = clean_text(data.get("notes"), 2000)

    ok_date, app_date = validate_date(data.get("application_date") or date.today().isoformat(), required=True)
    ok_iv, iv_date = validate_datetime(data.get("interview_date"))

    if not company:
        return jsonify({"error": "Company name is required."}), 400
    if not role:
        return jsonify({"error": "Job role is required."}), 400
    if app_type not in APPLICATION_TYPES:
        return jsonify({"error": "Invalid application type."}), 400
    if status not in APPLICATION_STATUSES:
        return jsonify({"error": "Invalid application status."}), 400
    if not ok_date:
        return jsonify({"error": "Invalid application date (use YYYY-MM-DD)."}), 400
    if not ok_iv:
        return jsonify({"error": "Invalid interview date/time."}), 400
    if not validate_url(job_url):
        return jsonify({"error": "Job URL must start with http:// or https://."}), 400

    uid = _uid()
    new_id = execute(
        """INSERT INTO applications
           (user_id, company_name, job_role, application_type, location,
            application_date, status, interview_date, job_url, job_description, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (uid, company, role, app_type, location, app_date, status, iv_date, job_url, job_desc, notes),
    )
    log_activity(uid, "application", f"Added application for {role} at {company} ({status}).")
    row = query_one("SELECT * FROM applications WHERE id = ? AND user_id = ?", (new_id, uid))
    return jsonify({"application": row, "message": "Application added successfully."}), 201


@api_bp.route("/applications/<int:app_id>", methods=["PUT", "PATCH"])
@api_login_required
def update_application(app_id: int):
    err = _check_csrf_or_error()
    if err:
        return err

    uid = _uid()
    existing = query_one("SELECT * FROM applications WHERE id = ? AND user_id = ?", (app_id, uid))
    if not existing:
        return jsonify({"error": "Application not found."}), 404

    data = request.get_json(silent=True) or {}
    company = clean_text(data.get("company_name", existing["company_name"]), 150)
    role = clean_text(data.get("job_role", existing["job_role"]), 150)
    app_type = clean_text(data.get("application_type", existing["application_type"]), 30)
    location = clean_text(data.get("location", existing["location"]), 120)
    status = clean_text(data.get("status", existing["status"]), 30)
    job_url = clean_text(data.get("job_url", existing["job_url"]), 300)
    job_desc = clean_text(data.get("job_description", existing["job_description"]), 8000)
    notes = clean_text(data.get("notes", existing["notes"]), 2000)

    raw_app_date = data.get("application_date", existing["application_date"])
    ok_date, app_date = validate_date(str(raw_app_date) if raw_app_date else "", required=True)
    raw_iv = data.get("interview_date", existing["interview_date"])
    ok_iv, iv_date = validate_datetime(str(raw_iv) if raw_iv else "")

    if not company or not role:
        return jsonify({"error": "Company name and job role are required."}), 400
    if app_type not in APPLICATION_TYPES or status not in APPLICATION_STATUSES:
        return jsonify({"error": "Invalid application type or status."}), 400
    if not ok_date or not ok_iv:
        return jsonify({"error": "Invalid date format provided."}), 400
    if not validate_url(job_url):
        return jsonify({"error": "Job URL must start with http:// or https://."}), 400

    execute(
        """UPDATE applications
           SET company_name = ?, job_role = ?, application_type = ?, location = ?,
               application_date = ?, status = ?, interview_date = ?, job_url = ?,
               job_description = ?, notes = ?
           WHERE id = ? AND user_id = ?""",
        (company, role, app_type, location, app_date, status, iv_date, job_url, job_desc, notes, app_id, uid),
    )
    log_activity(uid, "application", f"Updated {company} — {role} status to {status}.")
    updated = query_one("SELECT * FROM applications WHERE id = ? AND user_id = ?", (app_id, uid))
    return jsonify({"application": updated, "message": "Application updated."})


@api_bp.route("/applications/<int:app_id>", methods=["DELETE"])
@api_login_required
def delete_application(app_id: int):
    err = _check_csrf_or_error()
    if err:
        return err

    uid = _uid()
    existing = query_one(
        "SELECT company_name, job_role FROM applications WHERE id = ? AND user_id = ?",
        (app_id, uid),
    )
    if not existing:
        return jsonify({"error": "Application not found."}), 404

    execute("DELETE FROM applications WHERE id = ? AND user_id = ?", (app_id, uid))
    log_activity(uid, "application", f"Deleted application: {existing['job_role']} at {existing['company_name']}.")
    return jsonify({"message": "Application deleted."})


@api_bp.route("/applications/export", methods=["GET"])
@api_login_required
def export_applications_csv():
    uid = _uid()
    rows = query_all(
        """SELECT company_name, job_role, application_type, location,
                  application_date, status, interview_date, job_url, notes
           FROM applications
           WHERE user_id = ?
           ORDER BY application_date DESC""",
        (uid,),
    )
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        ["Company", "Role", "Type", "Location", "Applied Date", "Status", "Interview Date", "Job URL", "Notes"]
    )
    for r in rows:
        writer.writerow(
            [
                r["company_name"],
                r["job_role"],
                r["application_type"],
                r["location"],
                r["application_date"],
                r["status"],
                r["interview_date"] or "",
                r["job_url"],
                r["notes"],
            ]
        )
    return Response(
        buf.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=careerpilot-applications.csv"},
    )


# -----------------------------------------------------------------------------
# AI Resume Analyzer
# -----------------------------------------------------------------------------
def _deserialize_analysis(row: dict[str, Any]) -> dict[str, Any]:
    def parse_json(val: Any) -> list[str]:
        if isinstance(val, list):
            return val
        if not val:
            return []
        try:
            parsed = json.loads(val)
            return parsed if isinstance(parsed, list) else []
        except (TypeError, ValueError):
            return []

    return {
        "id": row["id"],
        "resume_filename": row["resume_filename"],
        "target_role": row["target_role"],
        "match_score": int(row["match_score"]),
        "score_explanation": row["score_explanation"],
        "extracted_skills": parse_json(row["extracted_skills_json"]),
        "matched_skills": parse_json(row["matched_skills_json"]),
        "missing_skills": parse_json(row["missing_skills_json"]),
        "suggestions": parse_json(row["suggestions_json"]),
        "job_description": row["job_description"] or "",
        "resume_excerpt": row["resume_excerpt"] or "",
        "analysis_mode": row["analysis_mode"],
        "provider_name": row["provider_name"],
        "created_at": str(row["created_at"]),
    }


@api_bp.route("/resume/analyses", methods=["GET"])
@api_login_required
def list_resume_analyses():
    rows = query_all(
        """SELECT * FROM resume_analyses
           WHERE user_id = ?
           ORDER BY id DESC
           LIMIT 20""",
        (_uid(),),
    )
    return jsonify({"analyses": [_deserialize_analysis(r) for r in rows]})


@api_bp.route("/resume/analyze", methods=["POST"])
@api_login_required
def run_resume_analysis():
    err = _check_csrf_or_error()
    if err:
        return err

    uid = _uid()
    target_role = clean_text(request.form.get("target_role"), 150)
    job_description = clean_text(request.form.get("job_description"), 8000)
    pasted_text = clean_text(request.form.get("resume_text"), 15000)
    use_saved = request.form.get("use_saved_resume") == "true"

    pdf_file = request.files.get("resume_file")
    resume_filename = "Pasted Resume Text"
    resume_text = pasted_text
    parser_method = "direct-text"

    if pdf_file and pdf_file.filename:
        valid, safe_name, msg = validate_pdf_upload(pdf_file)
        if not valid:
            return jsonify({"error": msg}), 400
        pdf_bytes = pdf_file.read()
        if not pdf_bytes:
            return jsonify({"error": "Uploaded PDF file is empty."}), 400

        try:
            extracted, parser_method = extract_text_from_pdf_bytes(pdf_bytes)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400

        if not extracted.strip() and not pasted_text:
            return jsonify(
                {
                    "error": (
                        "Could not extract readable text from this PDF (it may be a scanned image). "
                        "Please paste your resume text below or upload a text-based PDF."
                    )
                }
            ), 400

        resume_text = extracted or pasted_text
        resume_filename = safe_name

        # Save latest uploaded PDF to user's profile securely
        stored_name = f"{uid}_{uuid.uuid4().hex}_{safe_name}"
        target_path = safe_storage_path(current_app.config["UPLOAD_FOLDER"], stored_name)
        if target_path:
            target_path.write_bytes(pdf_bytes)
            old_profile = query_one(
                "SELECT resume_stored_name FROM student_profiles WHERE user_id = ?",
                (uid,),
            )
            if old_profile and old_profile["resume_stored_name"]:
                old_path = safe_storage_path(current_app.config["UPLOAD_FOLDER"], old_profile["resume_stored_name"])
                if old_path and old_path.exists():
                    old_path.unlink(missing_ok=True)
            execute(
                """UPDATE student_profiles
                   SET resume_filename = ?, resume_stored_name = ?, resume_text = ?
                   WHERE user_id = ?""",
                (safe_name, stored_name, resume_text[:15000], uid),
            )
    elif use_saved:
        prof = query_one(
            "SELECT resume_filename, resume_text FROM student_profiles WHERE user_id = ?",
            (uid,),
        )
        if not prof or not prof["resume_text"]:
            return jsonify({"error": "No saved resume text found in your profile. Please upload a PDF or paste text."}), 400
        resume_filename = prof["resume_filename"] or "Saved Profile Resume"
        resume_text = prof["resume_text"]
        parser_method = "saved-profile"

    if len(resume_text.strip()) < 20:
        return jsonify({"error": "Please upload a text-based PDF resume or paste at least 20 characters of resume text."}), 400

    result = analyze_resume(resume_text, job_description, target_role)
    excerpt = resume_text[:450].strip()

    analysis_id = execute(
        """INSERT INTO resume_analyses
           (user_id, resume_filename, target_role, match_score, score_explanation,
            extracted_skills_json, matched_skills_json, missing_skills_json,
            suggestions_json, job_description, resume_excerpt, analysis_mode, provider_name)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            uid,
            resume_filename,
            target_role,
            result["match_score"],
            result["score_explanation"],
            json.dumps(result["extracted_skills"]),
            json.dumps(result["matched_skills"]),
            json.dumps(result["missing_skills"]),
            json.dumps(result["suggestions"]),
            job_description,
            excerpt,
            result["analysis_mode"],
            result["provider_name"],
        ),
    )
    log_activity(
        uid,
        "resume",
        f"Analyzed {resume_filename} — {result['match_score']}% match ({result['provider_name']}).",
    )

    saved = query_one("SELECT * FROM resume_analyses WHERE id = ? AND user_id = ?", (analysis_id, uid))
    payload = _deserialize_analysis(saved)
    payload["parser_method"] = parser_method
    return jsonify({"analysis": payload, "message": "Resume analysis complete."}), 201


@api_bp.route("/resume/analyses/<int:analysis_id>", methods=["DELETE"])
@api_login_required
def delete_resume_analysis(analysis_id: int):
    err = _check_csrf_or_error()
    if err:
        return err
    uid = _uid()
    row = query_one("SELECT id FROM resume_analyses WHERE id = ? AND user_id = ?", (analysis_id, uid))
    if not row:
        return jsonify({"error": "Analysis record not found."}), 404
    execute("DELETE FROM resume_analyses WHERE id = ? AND user_id = ?", (analysis_id, uid))
    return jsonify({"message": "Analysis deleted."})


# -----------------------------------------------------------------------------
# AI Interview Preparation & Mock Sessions
# -----------------------------------------------------------------------------
@api_bp.route("/interviews/questions", methods=["GET"])
@api_login_required
def list_questions():
    uid = _uid()
    category = clean_text(request.args.get("category"), 40)
    difficulty = clean_text(request.args.get("difficulty"), 20)
    saved_only = request.args.get("saved") == "true"

    sql = "SELECT * FROM interview_questions WHERE user_id = ?"
    params: list[Any] = [uid]

    if category in QUESTION_CATEGORIES:
        sql += " AND category = ?"
        params.append(category)
    if difficulty in QUESTION_DIFFICULTIES:
        sql += " AND difficulty = ?"
        params.append(difficulty)
    if saved_only:
        sql += " AND is_saved = 1"

    sql += " ORDER BY id DESC"
    return jsonify({"questions": query_all(sql, params)})


@api_bp.route("/interviews/generate", methods=["POST"])
@api_login_required
def generate_questions_route():
    err = _check_csrf_or_error()
    if err:
        return err

    data = request.get_json(silent=True) or {}
    category = clean_text(data.get("category") or "Technical", 40)
    difficulty = clean_text(data.get("difficulty") or "Medium", 20)
    topic = clean_text(data.get("topic"), 120)
    job_description = clean_text(data.get("job_description"), 4000)
    ok_cnt, count = validate_int_range(data.get("count"), 1, 8, default=4)

    if category not in QUESTION_CATEGORIES:
        return jsonify({"error": "Invalid question category."}), 400
    if difficulty not in QUESTION_DIFFICULTIES + ("All",):
        return jsonify({"error": "Invalid difficulty level."}), 400
    if not ok_cnt or count is None:
        return jsonify({"error": "Question count must be between 1 and 8."}), 400
    if category == "Job Description" and not job_description.strip():
        return jsonify({"error": "Please paste a job description to generate JD-tailored questions."}), 400

    generated = generate_interview_questions(category, difficulty, topic, job_description, count)
    uid = _uid()
    inserted: list[dict[str, Any]] = []
    for item in generated["questions"]:
        qid = execute(
            """INSERT INTO interview_questions
               (user_id, category, difficulty, topic, question_text, model_answer,
                analysis_mode, provider_name)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                uid,
                item["category"],
                item["difficulty"],
                item["topic"],
                item["question"],
                item["answer"],
                generated["analysis_mode"],
                generated["provider_name"],
            ),
        )
        row = query_one("SELECT * FROM interview_questions WHERE id = ? AND user_id = ?", (qid, uid))
        if row:
            inserted.append(row)

    log_activity(
        uid,
        "interview",
        f"Generated {len(inserted)} {category} interview questions ({generated['provider_name']}).",
    )
    return jsonify(
        {
            "questions": inserted,
            "analysis_mode": generated["analysis_mode"],
            "provider_name": generated["provider_name"],
            "message": f"Generated {len(inserted)} questions.",
        }
    ), 201


@api_bp.route("/interviews/questions/<int:qid>/save", methods=["PATCH"])
@api_login_required
def toggle_save_question(qid: int):
    err = _check_csrf_or_error()
    if err:
        return err
    uid = _uid()
    row = query_one("SELECT id, is_saved FROM interview_questions WHERE id = ? AND user_id = ?", (qid, uid))
    if not row:
        return jsonify({"error": "Question not found."}), 404
    new_val = 0 if row["is_saved"] else 1
    execute("UPDATE interview_questions SET is_saved = ? WHERE id = ? AND user_id = ?", (new_val, qid, uid))
    return jsonify({"id": qid, "is_saved": new_val})


@api_bp.route("/interviews/questions/<int:qid>", methods=["DELETE"])
@api_login_required
def delete_question(qid: int):
    err = _check_csrf_or_error()
    if err:
        return err
    uid = _uid()
    row = query_one("SELECT id FROM interview_questions WHERE id = ? AND user_id = ?", (qid, uid))
    if not row:
        return jsonify({"error": "Question not found."}), 404
    execute("DELETE FROM interview_questions WHERE id = ? AND user_id = ?", (qid, uid))
    return jsonify({"message": "Question deleted."})


@api_bp.route("/interviews/sessions", methods=["GET"])
@api_login_required
def list_sessions():
    rows = query_all(
        "SELECT * FROM interview_sessions WHERE user_id = ? ORDER BY session_date DESC, id DESC",
        (_uid(),),
    )
    return jsonify({"sessions": rows})


@api_bp.route("/interviews/sessions", methods=["POST"])
@api_login_required
def create_session():
    err = _check_csrf_or_error()
    if err:
        return err

    data = request.get_json(silent=True) or {}
    title = clean_text(data.get("session_title"), 160)
    category = clean_text(data.get("category") or "Technical", 40)
    notes = clean_text(data.get("notes"), 1000)

    ok_q, q_count = validate_int_range(data.get("questions_practiced"), 0, 200, default=5)
    ok_score, score = validate_int_range(data.get("score"), 0, 100, default=0)
    ok_dur, duration = validate_int_range(data.get("duration_minutes"), 1, 300, default=30)
    ok_date, s_date = validate_date(data.get("session_date") or date.today().isoformat(), required=True)

    if not title:
        return jsonify({"error": "Session title is required."}), 400
    if category not in SESSION_CATEGORIES:
        return jsonify({"error": "Invalid session category."}), 400
    if not (ok_q and ok_score and ok_dur and ok_date):
        return jsonify({"error": "Please enter valid numeric values and session date."}), 400

    uid = _uid()
    sid = execute(
        """INSERT INTO interview_sessions
           (user_id, session_title, category, questions_practiced, score, duration_minutes, notes, session_date)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (uid, title, category, q_count, score, duration, notes, s_date),
    )
    log_activity(uid, "interview", f"Logged mock session: {title} ({score}%).")
    row = query_one("SELECT * FROM interview_sessions WHERE id = ? AND user_id = ?", (sid, uid))
    return jsonify({"session": row, "message": "Practice session recorded."}), 201


@api_bp.route("/interviews/sessions/<int:sid>", methods=["DELETE"])
@api_login_required
def delete_session(sid: int):
    err = _check_csrf_or_error()
    if err:
        return err
    uid = _uid()
    row = query_one("SELECT id FROM interview_sessions WHERE id = ? AND user_id = ?", (sid, uid))
    if not row:
        return jsonify({"error": "Session not found."}), 404
    execute("DELETE FROM interview_sessions WHERE id = ? AND user_id = ?", (sid, uid))
    return jsonify({"message": "Session deleted."})


# -----------------------------------------------------------------------------
# Skills Tracker & Learning Progress
# -----------------------------------------------------------------------------
@api_bp.route("/skills", methods=["GET"])
@api_login_required
def list_skills():
    uid = _uid()
    skills = query_all(
        "SELECT * FROM skills WHERE user_id = ? ORDER BY progress DESC, skill_name ASC",
        (uid,),
    )
    logs = query_all(
        """SELECT lp.*, s.skill_name
           FROM learning_progress lp
           LEFT JOIN skills s ON s.id = lp.skill_id
           WHERE lp.user_id = ?
           ORDER BY lp.logged_date DESC, lp.id DESC
           LIMIT 20""",
        (uid,),
    )

    latest_analysis = query_one(
        "SELECT missing_skills_json FROM resume_analyses WHERE user_id = ? ORDER BY id DESC LIMIT 1",
        (uid,),
    )
    missing_skills: list[str] = []
    if latest_analysis and latest_analysis["missing_skills_json"]:
        try:
            parsed = json.loads(latest_analysis["missing_skills_json"])
            if isinstance(parsed, list):
                missing_skills = parsed
        except (TypeError, ValueError):
            pass

    recommendations = generate_learning_recommendations(skills, missing_skills)
    return jsonify(
        {
            "skills": skills,
            "logs": logs,
            "missing_from_jd": missing_skills,
            "recommendations": recommendations,
        }
    )


@api_bp.route("/skills", methods=["POST"])
@api_login_required
def create_skill():
    err = _check_csrf_or_error()
    if err:
        return err

    data = request.get_json(silent=True) or {}
    name = clean_text(data.get("skill_name"), 100)
    category = clean_text(data.get("category") or "Languages", 40)
    priority = clean_text(data.get("priority") or "Medium", 20)
    notes = clean_text(data.get("notes"), 255)
    ok_prog, progress = validate_int_range(data.get("progress"), 0, 100, default=0)
    ok_target, target = validate_int_range(data.get("target_level"), 0, 100, default=80)

    if not name:
        return jsonify({"error": "Skill name is required."}), 400
    if category not in SKILL_CATEGORIES:
        return jsonify({"error": "Invalid skill category."}), 400
    if priority not in SKILL_PRIORITIES:
        return jsonify({"error": "Invalid priority."}), 400
    if not ok_prog or not ok_target:
        return jsonify({"error": "Progress and target level must be between 0 and 100."}), 400

    uid = _uid()
    if query_one("SELECT id FROM skills WHERE user_id = ? AND LOWER(skill_name) = LOWER(?)", (uid, name)):
        return jsonify({"error": f"'{name}' is already in your skill tracker."}), 409

    sid = execute(
        """INSERT INTO skills (user_id, skill_name, category, progress, target_level, priority, notes)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (uid, name, category, progress, target, priority, notes),
    )
    log_activity(uid, "skill", f"Added skill {name} ({progress}% / {target}% target).")
    return jsonify({"skill": query_one("SELECT * FROM skills WHERE id = ?", (sid,)), "message": "Skill added."}), 201


@api_bp.route("/skills/<int:skill_id>", methods=["PUT", "PATCH"])
@api_login_required
def update_skill(skill_id: int):
    err = _check_csrf_or_error()
    if err:
        return err

    uid = _uid()
    existing = query_one("SELECT * FROM skills WHERE id = ? AND user_id = ?", (skill_id, uid))
    if not existing:
        return jsonify({"error": "Skill not found."}), 404

    data = request.get_json(silent=True) or {}
    name = clean_text(data.get("skill_name", existing["skill_name"]), 100)
    category = clean_text(data.get("category", existing["category"]), 40)
    priority = clean_text(data.get("priority", existing["priority"]), 20)
    notes = clean_text(data.get("notes", existing["notes"]), 255)
    ok_prog, progress = validate_int_range(data.get("progress", existing["progress"]), 0, 100)
    ok_target, target = validate_int_range(data.get("target_level", existing["target_level"]), 0, 100)

    if not name or category not in SKILL_CATEGORIES or priority not in SKILL_PRIORITIES:
        return jsonify({"error": "Invalid skill fields."}), 400
    if not ok_prog or not ok_target:
        return jsonify({"error": "Progress and target must be between 0 and 100."}), 400

    execute(
        """UPDATE skills
           SET skill_name = ?, category = ?, progress = ?, target_level = ?, priority = ?, notes = ?
           WHERE id = ? AND user_id = ?""",
        (name, category, progress, target, priority, notes, skill_id, uid),
    )
    return jsonify({"skill": query_one("SELECT * FROM skills WHERE id = ?", (skill_id,)), "message": "Skill updated."})


@api_bp.route("/skills/<int:skill_id>", methods=["DELETE"])
@api_login_required
def delete_skill(skill_id: int):
    err = _check_csrf_or_error()
    if err:
        return err
    uid = _uid()
    row = query_one("SELECT skill_name FROM skills WHERE id = ? AND user_id = ?", (skill_id, uid))
    if not row:
        return jsonify({"error": "Skill not found."}), 404
    execute("DELETE FROM skills WHERE id = ? AND user_id = ?", (skill_id, uid))
    log_activity(uid, "skill", f"Removed skill {row['skill_name']}.")
    return jsonify({"message": "Skill deleted."})


@api_bp.route("/skills/progress", methods=["POST"])
@api_login_required
def log_learning_progress():
    err = _check_csrf_or_error()
    if err:
        return err

    data = request.get_json(silent=True) or {}
    topic = clean_text(data.get("topic"), 180)
    resource = clean_text(data.get("resource"), 255)
    notes = clean_text(data.get("notes"), 255)
    ok_hrs, hours = validate_float_range(data.get("hours_spent"), 0.1, 24.0)
    ok_date, log_date = validate_date(data.get("logged_date") or date.today().isoformat(), required=True)
    skill_id_raw = data.get("skill_id")

    if not topic:
        return jsonify({"error": "Study topic is required."}), 400
    if not ok_hrs or hours is None:
        return jsonify({"error": "Hours spent must be between 0.1 and 24."}), 400
    if not ok_date:
        return jsonify({"error": "Invalid date format."}), 400

    uid = _uid()
    skill_id = None
    if skill_id_raw:
        ok_sid, sid_val = validate_int_range(skill_id_raw, 1, 99999999)
        if ok_sid and sid_val:
            owned = query_one("SELECT id FROM skills WHERE id = ? AND user_id = ?", (sid_val, uid))
            if owned:
                skill_id = sid_val

    log_id = execute(
        """INSERT INTO learning_progress (user_id, skill_id, topic, hours_spent, resource, notes, logged_date)
           VALUES (?, ?, ?, ?, ?, ?, ?)""",
        (uid, skill_id, topic, hours, resource, notes, log_date),
    )
    log_activity(uid, "study", f"Logged {hours}h studying '{topic}'.")
    return jsonify({"id": log_id, "message": "Learning progress logged."}), 201


# -----------------------------------------------------------------------------
# Placement Analytics
# -----------------------------------------------------------------------------
@api_bp.route("/analytics", methods=["GET"])
@api_login_required
def analytics_data():
    uid = _uid()

    # 1. Application status distribution
    status_rows = query_all(
        "SELECT status, COUNT(*) AS cnt FROM applications WHERE user_id = ? GROUP BY status",
        (uid,),
    )
    app_counts = {s: 0 for s in APPLICATION_STATUSES}
    for row in status_rows:
        app_counts[row["status"]] = int(row["cnt"])

    # 2. Weekly preparation hours (last 7 days)
    today = date.today()
    days = [(today - timedelta(days=i)) for i in range(6, -1, -1)]
    day_map = {d.isoformat(): 0.0 for d in days}
    log_rows = query_all(
        """SELECT logged_date, SUM(hours_spent) AS total
           FROM learning_progress
           WHERE user_id = ? AND logged_date >= ?
           GROUP BY logged_date""",
        (uid, days[0].isoformat()),
    )
    for row in log_rows:
        key = str(row["logged_date"])
        if key in day_map:
            day_map[key] = round(float(row["total"]), 2)

    weekly_labels = [d.strftime("%a %d") for d in days]
    weekly_hours = [day_map[d.isoformat()] for d in days]

    # 3. Skill proficiency comparison
    skill_rows = query_all(
        "SELECT skill_name, progress, target_level, category FROM skills WHERE user_id = ? ORDER BY progress DESC LIMIT 10",
        (uid,),
    )

    # 4. Interview performance history
    session_rows = query_all(
        """SELECT session_title, score, category, session_date
           FROM interview_sessions
           WHERE user_id = ?
           ORDER BY session_date ASC, id ASC
           LIMIT 12""",
        (uid,),
    )

    return jsonify(
        {
            "application_status": {
                "labels": list(APPLICATION_STATUSES),
                "values": [app_counts[s] for s in APPLICATION_STATUSES],
            },
            "weekly_prep": {
                "labels": weekly_labels,
                "values": weekly_hours,
                "total_hours": round(sum(weekly_hours), 1),
            },
            "skills": {
                "labels": [r["skill_name"] for r in skill_rows],
                "progress": [int(r["progress"]) for r in skill_rows],
                "target": [int(r["target_level"]) for r in skill_rows],
            },
            "interviews": {
                "labels": [f"{r['session_date']} ({r['session_title'][:18]})" for r in session_rows],
                "scores": [int(r["score"]) for r in session_rows],
            },
        }
    )


# -----------------------------------------------------------------------------
# Student Profile Management
# -----------------------------------------------------------------------------
@api_bp.route("/profile", methods=["GET"])
@api_login_required
def get_profile():
    uid = _uid()
    user = query_one("SELECT id, full_name, email, created_at FROM users WHERE id = ?", (uid,))
    profile = query_one("SELECT * FROM student_profiles WHERE user_id = ?", (uid,))
    skills = query_all(
        "SELECT id, skill_name, category, progress FROM skills WHERE user_id = ? ORDER BY progress DESC",
        (uid,),
    )
    return jsonify({"user": user, "profile": profile, "skills": skills})


@api_bp.route("/profile", methods=["PUT"])
@api_login_required
def update_profile():
    err = _check_csrf_or_error()
    if err:
        return err

    uid = _uid()
    data = request.get_json(silent=True) or {}
    full_name = clean_text(data.get("full_name"), 120)
    college = clean_text(data.get("college"), 180)
    degree = clean_text(data.get("degree"), 120)
    branch = clean_text(data.get("branch"), 120)
    target_roles = clean_text(data.get("target_roles"), 255)
    career_interests = clean_text(data.get("career_interests"), 1000)
    bio = clean_text(data.get("bio"), 1000)
    github_url = clean_text(data.get("github_url"), 255)
    linkedin_url = clean_text(data.get("linkedin_url"), 255)

    ok_year, grad_year = validate_int_range(data.get("graduation_year"), 2020, 2035, default=None)
    raw_year = data.get("graduation_year")
    if raw_year is None or str(raw_year).strip() == "":
        ok_year, grad_year = True, None
    ok_cgpa, cgpa = validate_float_range(data.get("cgpa"), 0.0, 10.0, default=None)

    if len(full_name) < 2:
        return jsonify({"error": "Full name must be at least 2 characters."}), 400
    if not ok_year:
        return jsonify({"error": "Graduation year must be between 2020 and 2035."}), 400
    if not ok_cgpa:
        return jsonify({"error": "CGPA must be between 0 and 10."}), 400
    if not validate_url(github_url) or not validate_url(linkedin_url):
        return jsonify({"error": "Profile URLs must start with http:// or https://."}), 400

    execute("UPDATE users SET full_name = ? WHERE id = ?", (full_name, uid))
    execute(
        """UPDATE student_profiles
           SET college = ?, degree = ?, branch = ?, graduation_year = ?, cgpa = ?,
               target_roles = ?, career_interests = ?, bio = ?, github_url = ?, linkedin_url = ?
           WHERE user_id = ?""",
        (college, degree, branch, grad_year, cgpa, target_roles, career_interests, bio, github_url, linkedin_url, uid),
    )
    log_activity(uid, "profile", "Updated student profile details.")
    return jsonify({"message": "Profile updated successfully."})


@api_bp.route("/profile/resume", methods=["POST"])
@api_login_required
def upload_profile_resume():
    err = _check_csrf_or_error()
    if err:
        return err
    pdf_file = request.files.get("resume_file")
    valid, safe_name, msg = validate_pdf_upload(pdf_file)
    if not valid:
        return jsonify({"error": msg}), 400

    uid = _uid()
    pdf_bytes = pdf_file.read()
    try:
        extracted, method = extract_text_from_pdf_bytes(pdf_bytes)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    stored_name = f"{uid}_{uuid.uuid4().hex}_{safe_name}"
    target_path = safe_storage_path(current_app.config["UPLOAD_FOLDER"], stored_name)
    if not target_path:
        return jsonify({"error": "Invalid upload destination."}), 400
    target_path.write_bytes(pdf_bytes)

    old_profile = query_one("SELECT resume_stored_name FROM student_profiles WHERE user_id = ?", (uid,))
    if old_profile and old_profile["resume_stored_name"]:
        old_path = safe_storage_path(current_app.config["UPLOAD_FOLDER"], old_profile["resume_stored_name"])
        if old_path and old_path.exists():
            old_path.unlink(missing_ok=True)

    execute(
        """UPDATE student_profiles
           SET resume_filename = ?, resume_stored_name = ?, resume_text = ?
           WHERE user_id = ?""",
        (safe_name, stored_name, extracted[:15000], uid),
    )
    log_activity(uid, "resume", f"Uploaded default profile resume: {safe_name}.")
    return jsonify(
        {
            "resume_filename": safe_name,
            "extracted_chars": len(extracted),
            "parser_method": method,
            "message": "Resume uploaded successfully.",
        }
    )


# -----------------------------------------------------------------------------
# Optional Sample Data Loader
# -----------------------------------------------------------------------------
@api_bp.route("/sample-data", methods=["POST"])
@api_login_required
def load_sample_data():
    err = _check_csrf_or_error()
    if err:
        return err
    result = load_sample_data_for_user(_uid())
    if result.get("skipped"):
        return jsonify({"message": "Sample data skipped because you already have applications tracked."}), 200
    return jsonify({"message": "Sample placement data loaded. You can edit or delete any entry anytime.", "details": result}), 201
