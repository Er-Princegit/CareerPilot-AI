"""Domain constants, enums, and input validation helpers."""

from __future__ import annotations

import re
from datetime import datetime
from typing import Any

APPLICATION_TYPES = ("Internship", "Full-Time", "Apprenticeship", "Freelance")
APPLICATION_STATUSES = ("Applied", "Shortlisted", "Interview", "Selected", "Rejected")

SKILL_CATEGORIES = (
    "Languages",
    "Web Development",
    "Databases",
    "AI & ML",
    "CS Core",
    "Cloud & DevOps",
    "Tools",
)
SKILL_PRIORITIES = ("High", "Medium", "Low")

QUESTION_CATEGORIES = ("Technical", "HR", "Job Description", "System Design")
QUESTION_DIFFICULTIES = ("Easy", "Medium", "Hard")
SESSION_CATEGORIES = ("Technical", "HR", "Mixed", "System Design")

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
URL_RE = re.compile(r"^https?://[^\s]+$", re.IGNORECASE)


def validate_email(email: str) -> bool:
    return bool(email and len(email) <= 190 and EMAIL_RE.match(email.strip()))


def validate_url(url: str) -> bool:
    if not url:
        return True
    return len(url) <= 300 and bool(URL_RE.match(url.strip()))


def validate_date(value: str | None, required: bool = False) -> tuple[bool, str | None]:
    if not value or not value.strip():
        return (not required, None)
    clean = value.strip()
    try:
        datetime.strptime(clean, "%Y-%m-%d")
        return (True, clean)
    except ValueError:
        return (False, None)


def validate_datetime(value: str | None) -> tuple[bool, str | None]:
    if not value or not value.strip():
        return (True, None)
    clean = value.strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(clean, fmt)
            return (True, dt.strftime("%Y-%m-%d %H:%M:%S"))
        except ValueError:
            continue
    return (False, None)


def validate_int_range(value: Any, low: int, high: int, default: int | None = None) -> tuple[bool, int | None]:
    if value is None or (isinstance(value, str) and not value.strip()):
        return (default is not None, default)
    try:
        num = int(value)
    except (TypeError, ValueError):
        return (False, None)
    if low <= num <= high:
        return (True, num)
    return (False, None)


def validate_float_range(value: Any, low: float, high: float, default: float | None = None) -> tuple[bool, float | None]:
    if value is None or (isinstance(value, str) and not value.strip()):
        return (True, default)
    try:
        num = float(value)
    except (TypeError, ValueError):
        return (False, None)
    if low <= num <= high:
        return (True, round(num, 2))
    return (False, None)


def clean_text(value: Any, max_length: int = 5000) -> str:
    if value is None:
        return ""
    return str(value).strip()[:max_length]
