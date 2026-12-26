"""Automated test helper utilities for CareerPilot AI."""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

from app import create_app
from config import TestingConfig


def make_simple_pdf(text: str) -> bytes:
    """Create a valid minimal single-page PDF containing literal readable text."""
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    content = f"BT /F1 12 Tf 40 740 Td ({escaped}) Tj ET".encode("latin-1")
    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        f"4 0 obj << /Length {len(content)} >> stream\n".encode("latin-1") + content + b"\nendstream endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objs:
        offsets.append(len(out))
        out.extend(obj)
    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objs) + 1}\n".encode("latin-1"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("latin-1"))
    out.extend(
        f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )
    return bytes(out)


class CareerPilotTestCase(unittest.TestCase):
    """Base test case providing an isolated temp DB & upload folder per test."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        tmp_path = Path(self._tmp.name)

        class LocalTestConfig(TestingConfig):
            SQLITE_PATH = str(tmp_path / "test.db")
            UPLOAD_FOLDER = str(tmp_path / "uploads")

        self.app = create_app(LocalTestConfig)
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def get_csrf(self, path: str = "/auth/register") -> str:
        resp = self.client.get(path)
        html = resp.get_data(as_text=True)
        match = re.search(r'name="csrf-token" content="([^"]+)"', html)
        if not match:
            match = re.search(r'name="csrf_token" value="([^"]+)"', html)
        self.assertIsNotNone(match, f"CSRF token missing on {path}")
        return match.group(1)

    def register_and_login(self, name: str = "Test Student", email: str = "student@college.edu", password: str = "Pass1234") -> str:
        token = self.get_csrf("/auth/register")
        resp = self.client.post(
            "/auth/register",
            data={
                "csrf_token": token,
                "full_name": name,
                "email": email,
                "password": password,
                "confirm_password": password,
            },
            follow_redirects=False,
        )
        self.assertEqual(resp.status_code, 302)
        return self.get_csrf("/dashboard")
