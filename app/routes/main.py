"""Main page blueprint: landing page and protected dashboard views."""

from __future__ import annotations

from flask import Blueprint, abort, current_app, redirect, render_template, send_file, session, url_for

from app.services.db import query_one
from app.services.security import login_required, safe_storage_path

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def landing():
    if "user_id" in session:
        return redirect(url_for("main.dashboard"))
    return render_template("landing.html")


@main_bp.route("/dashboard")
@login_required
def dashboard():
    return render_template("dashboard/index.html", active_page="dashboard")


@main_bp.route("/applications")
@login_required
def applications():
    return render_template("dashboard/applications.html", active_page="applications")


@main_bp.route("/resume")
@login_required
def resume():
    return render_template("dashboard/resume.html", active_page="resume")


@main_bp.route("/interviews")
@login_required
def interviews():
    return render_template("dashboard/interviews.html", active_page="interviews")


@main_bp.route("/skills")
@login_required
def skills():
    return render_template("dashboard/skills.html", active_page="skills")


@main_bp.route("/analytics")
@login_required
def analytics():
    return render_template("dashboard/analytics.html", active_page="analytics")


@main_bp.route("/profile")
@login_required
def profile():
    return render_template("dashboard/profile.html", active_page="profile")


@main_bp.route("/resume/download")
@login_required
def download_resume():
    """Securely serve the authenticated user's own stored PDF resume."""
    row = query_one(
        "SELECT resume_filename, resume_stored_name FROM student_profiles WHERE user_id = ?",
        (session["user_id"],),
    )
    if not row or not row["resume_stored_name"]:
        abort(404)
    path = safe_storage_path(current_app.config["UPLOAD_FOLDER"], row["resume_stored_name"])
    if not path or not path.exists():
        abort(404)
    return send_file(
        path,
        as_attachment=True,
        download_name=row["resume_filename"] or "resume.pdf",
        mimetype="application/pdf",
    )
