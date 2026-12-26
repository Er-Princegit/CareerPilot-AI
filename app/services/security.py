"""Security utilities: CSRF tokens, auth decorators, and upload validation."""

from __future__ import annotations

import hmac
import secrets
from functools import wraps
from pathlib import Path
from typing import Callable

from flask import current_app, jsonify, redirect, request, session, url_for
from werkzeug.utils import secure_filename


def get_csrf_token() -> str:
    """Return (or lazily generate) the per-session CSRF token."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def verify_csrf_token(candidate: str | None) -> bool:
    """Constant-time check comparing provided CSRF token against session token."""
    if not current_app.config.get("CSRF_ENABLED", True):
        return True
    expected = session.get("_csrf_token")
    if not expected or not candidate:
        return False
    return hmac.compare_digest(expected, candidate)


def require_csrf() -> bool:
    """Validate CSRF token from X-CSRF-Token header or form field."""
    token = (
        request.headers.get("X-CSRF-Token")
        or request.form.get("csrf_token")
        or (request.get_json(silent=True) or {}).get("csrf_token")
    )
    return verify_csrf_token(token)


def login_required(view: Callable):
    """Protect HTML dashboard views; redirect unauthenticated visitors to login."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("auth.login", next=request.path))
        return view(*args, **kwargs)

    return wrapped


def api_login_required(view: Callable):
    """Protect JSON REST endpoints; return HTTP 401 when unauthenticated."""

    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"error": "Authentication required."}), 401
        return view(*args, **kwargs)

    return wrapped


def validate_pdf_upload(file_storage) -> tuple[bool, str, str]:
    """Validate extension, non-empty filename, and PDF magic bytes (%PDF-).

    Returns (is_valid, safe_original_name, error_message).
    """
    if not file_storage or not file_storage.filename:
        return (False, "", "Please select a PDF resume file to upload.")

    safe_name = secure_filename(file_storage.filename)
    if not safe_name or not safe_name.lower().endswith(".pdf"):
        return (False, "", "Only .pdf resume files are allowed.")

    stream = file_storage.stream
    pos = stream.tell()
    header = stream.read(5)
    stream.seek(pos)
    if header != b"%PDF-":
        return (False, "", "Invalid PDF file. The uploaded file does not contain a valid PDF header.")

    return (True, safe_name, "")


def safe_storage_path(upload_folder: str, stored_name: str) -> Path | None:
    """Resolve a stored upload filename strictly inside upload_folder."""
    base = Path(upload_folder).resolve()
    target = (base / Path(stored_name).name).resolve()
    if base not in target.parents:
        return None
    return target
