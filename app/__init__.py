"""Flask application factory for CareerPilot AI."""

from __future__ import annotations

from flask import Flask, jsonify, render_template, request, session

from app.services.ai_service import get_ai_status
from app.services.db import close_db, init_db, query_one
from app.services.security import get_csrf_token
from config import Config


def create_app(config_class: type = Config) -> Flask:
    """Create and configure the CareerPilot AI Flask application."""
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static",
    )
    app.config.from_object(config_class)

    # Register DB lifecycle hooks & initialize schema
    app.teardown_appcontext(close_db)
    init_db(app)

    # Register Blueprints
    from app.routes.api import api_bp
    from app.routes.auth import auth_bp
    from app.routes.main import main_bp

    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(api_bp)

    # Template context helpers
    @app.context_processor
    def inject_globals():
        current_user = None
        if "user_id" in session:
            current_user = query_one(
                "SELECT id, full_name, email, role, created_at FROM users WHERE id = ?",
                (session["user_id"],),
            )
            if not current_user:
                session.clear()
        return {
            "csrf_token": get_csrf_token,
            "current_user": current_user,
            "ai_status": get_ai_status(),
            "db_engine": app.config.get("DB_ENGINE", "sqlite").upper(),
        }

    # Security headers on every response
    @app.after_request
    def apply_security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response

    # Friendly error handlers
    @app.errorhandler(413)
    def handle_file_too_large(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "File exceeds the 5 MB upload limit."}), 413
        return render_template("error.html", code=413, message="Uploaded file exceeds the 5 MB limit."), 413

    @app.errorhandler(404)
    def handle_not_found(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "Resource not found."}), 404
        return render_template("error.html", code=404, message="The page you requested could not be found."), 404

    @app.errorhandler(500)
    def handle_server_error(_err):
        if request.path.startswith("/api/"):
            return jsonify({"error": "An unexpected server error occurred."}), 500
        return render_template("error.html", code=500, message="Something went wrong. Please try again."), 500

    return app
