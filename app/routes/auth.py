"""Authentication blueprint: registration, login, and logout."""

from __future__ import annotations

from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app.models.schemas import clean_text, validate_email
from app.services.db import execute, log_activity, query_one
from app.services.security import require_csrf

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("main.dashboard"))

    errors: dict[str, str] = {}
    form_data = {"full_name": "", "email": ""}

    if request.method == "POST":
        if not require_csrf():
            flash("Invalid or expired security token. Please try again.", "error")
            return render_template("auth/register.html", errors=errors, form_data=form_data), 400

        full_name = clean_text(request.form.get("full_name"), 120)
        email = clean_text(request.form.get("email"), 190).lower()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""

        form_data = {"full_name": full_name, "email": email}

        if len(full_name) < 2:
            errors["full_name"] = "Full name must be at least 2 characters."
        if not validate_email(email):
            errors["email"] = "Please enter a valid email address."
        elif query_one("SELECT id FROM users WHERE email = ?", (email,)):
            errors["email"] = "An account with this email already exists."

        if len(password) < 8:
            errors["password"] = "Password must be at least 8 characters long."
        elif not any(ch.isdigit() for ch in password) or not any(ch.isalpha() for ch in password):
            errors["password"] = "Password must include both letters and numbers."

        if password != confirm_password:
            errors["confirm_password"] = "Passwords do not match."

        if not errors:
            pw_hash = generate_password_hash(password, method="pbkdf2:sha256:600000")
            user_id = execute(
                "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
                (full_name, email, pw_hash),
            )
            execute(
                "INSERT INTO student_profiles (user_id) VALUES (?)",
                (user_id,),
            )
            log_activity(user_id, "auth", "Created CareerPilot AI student account.")

            session.clear()
            session["user_id"] = user_id
            session.permanent = True
            flash("Welcome to CareerPilot AI! Your account is ready.", "success")
            return redirect(url_for("main.dashboard"))

    return render_template("auth/register.html", errors=errors, form_data=form_data)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if "user_id" in session:
        return redirect(url_for("main.dashboard"))

    error = ""
    email_val = ""

    if request.method == "POST":
        if not require_csrf():
            flash("Invalid or expired security token. Please try again.", "error")
            return render_template("auth/login.html", error="Security validation failed.", email=email_val), 400

        email_val = clean_text(request.form.get("email"), 190).lower()
        password = request.form.get("password") or ""

        if not validate_email(email_val) or not password:
            error = "Please enter your email address and password."
        else:
            user = query_one(
                "SELECT id, full_name, email, password_hash FROM users WHERE email = ?",
                (email_val,),
            )
            if not user or not check_password_hash(user["password_hash"], password):
                error = "Invalid email or password."
            else:
                session.clear()
                session["user_id"] = user["id"]
                session.permanent = bool(request.form.get("remember"))
                log_activity(user["id"], "auth", "Signed in to dashboard.")

                next_url = request.args.get("next", "")
                if next_url and next_url.startswith("/") and not next_url.startswith("//"):
                    return redirect(next_url)
                return redirect(url_for("main.dashboard"))

    return render_template("auth/login.html", error=error, email=email_val)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    if not require_csrf():
        flash("Invalid security token.", "error")
        return redirect(url_for("main.dashboard"))
    user_id = session.get("user_id")
    if user_id:
        log_activity(user_id, "auth", "Signed out.")
    session.clear()
    flash("You have been signed out safely.", "success")
    return redirect(url_for("main.landing"))
