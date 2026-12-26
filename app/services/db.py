"""Dual-engine database adapter supporting MySQL (PyMySQL) and SQLite.

All queries use parameterized placeholders (`?`) which are transparently adapted
to `%s` when running against MySQL, eliminating SQL injection risks.
"""

from __future__ import annotations

import os
import sqlite3
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, Iterable

from flask import current_app, g

BASE_DIR = Path(__file__).resolve().parents[2]


def _normalize_row(row: dict[str, Any]) -> dict[str, Any]:
    """Normalize MySQL/SQLite native types into consistent JSON-safe values."""
    normalized: dict[str, Any] = {}
    for key, val in row.items():
        if isinstance(val, datetime):
            normalized[key] = val.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(val, date):
            normalized[key] = val.isoformat()
        elif isinstance(val, Decimal):
            normalized[key] = float(val)
        else:
            normalized[key] = val
    return normalized


def _is_mysql() -> bool:
    return current_app.config.get("DB_ENGINE", "sqlite").lower() == "mysql"


def _adapt_sql(sql: str) -> str:
    if _is_mysql():
        return sql.replace("?", "%s")
    return sql


def _open_connection():
    if _is_mysql():
        import pymysql  # type: ignore
        import pymysql.cursors  # type: ignore

        return pymysql.connect(
            host=current_app.config["MYSQL_HOST"],
            port=current_app.config["MYSQL_PORT"],
            user=current_app.config["MYSQL_USER"],
            password=current_app.config["MYSQL_PASSWORD"],
            database=current_app.config["MYSQL_DATABASE"],
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor,
            autocommit=False,
        )

    db_path = Path(current_app.config["SQLITE_PATH"])
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), detect_types=sqlite3.PARSE_DECLTYPES)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def get_db():
    """Return a request-scoped database connection."""
    if "db_conn" not in g:
        g.db_conn = _open_connection()
    return g.db_conn


def close_db(_error: BaseException | None = None) -> None:
    """Close request-scoped database connection if open."""
    conn = g.pop("db_conn", None)
    if conn is not None:
        conn.close()


def query_all(sql: str, params: Iterable[Any] = ()) -> list[dict[str, Any]]:
    """Execute a SELECT query and return rows as plain dicts."""
    conn = get_db()
    adapted = _adapt_sql(sql)
    if _is_mysql():
        with conn.cursor() as cur:
            cur.execute(adapted, tuple(params))
            return [_normalize_row(dict(row)) for row in cur.fetchall()]
    cur = conn.execute(adapted, tuple(params))
    return [_normalize_row(dict(row)) for row in cur.fetchall()]


def query_one(sql: str, params: Iterable[Any] = ()) -> dict[str, Any] | None:
    """Execute a SELECT query and return the first row as a dict or None."""
    rows = query_all(sql, params)
    return rows[0] if rows else None


def execute(sql: str, params: Iterable[Any] = (), commit: bool = True) -> int:
    """Execute INSERT/UPDATE/DELETE and return lastrowid (or rowcount for updates)."""
    conn = get_db()
    adapted = _adapt_sql(sql)
    if _is_mysql():
        with conn.cursor() as cur:
            cur.execute(adapted, tuple(params))
            result = cur.lastrowid or cur.rowcount
    else:
        cur = conn.execute(adapted, tuple(params))
        result = cur.lastrowid if sql.lstrip().upper().startswith("INSERT") else cur.rowcount
    if commit:
        conn.commit()
    return int(result)


def log_activity(user_id: int, action_type: str, description: str) -> None:
    """Record a user activity event in activity_logs."""
    execute(
        "INSERT INTO activity_logs (user_id, action_type, description) VALUES (?, ?, ?)",
        (user_id, action_type[:60], description[:255]),
    )


def init_db(app) -> None:
    """Initialize relational schema for the configured database engine."""
    with app.app_context():
        if _is_mysql():
            schema_file = BASE_DIR / "migrations" / "schema_mysql.sql"
            sql_text = schema_file.read_text(encoding="utf-8")
            # Strip SQL line comments so split statements stay clean on PyMySQL
            cleaned_lines = [
                line for line in sql_text.splitlines() if not line.strip().startswith("--")
            ]
            statements = [s.strip() for s in "\n".join(cleaned_lines).split(";") if s.strip()]
            target_db = app.config["MYSQL_DATABASE"]

            import pymysql  # type: ignore

            try:
                conn = pymysql.connect(
                    host=app.config["MYSQL_HOST"],
                    port=app.config["MYSQL_PORT"],
                    user=app.config["MYSQL_USER"],
                    password=app.config["MYSQL_PASSWORD"],
                    database=target_db,
                    charset="utf8mb4",
                    autocommit=True,
                )
                skip_db_ddl = True
            except Exception:
                conn = pymysql.connect(
                    host=app.config["MYSQL_HOST"],
                    port=app.config["MYSQL_PORT"],
                    user=app.config["MYSQL_USER"],
                    password=app.config["MYSQL_PASSWORD"],
                    charset="utf8mb4",
                    autocommit=True,
                )
                skip_db_ddl = False

            try:
                with conn.cursor() as cur:
                    for clean in statements:
                        upper = clean.upper()
                        if skip_db_ddl and (upper.startswith("CREATE DATABASE") or upper.startswith("USE ")):
                            continue
                        cur.execute(clean)
            finally:
                conn.close()
        else:
            schema_file = BASE_DIR / "migrations" / "schema_sqlite.sql"
            sql_text = schema_file.read_text(encoding="utf-8")
            conn = _open_connection()
            try:
                conn.executescript(sql_text)
                conn.commit()
            finally:
                conn.close()

        # Ensure upload folder exists
        os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
