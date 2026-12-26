"""PDF resume validation, text extraction, and honest fallback AI analysis tests."""

from __future__ import annotations

import io

from tests.base import CareerPilotTestCase, make_simple_pdf


class TestResumeAndPDF(CareerPilotTestCase):
    def test_pdf_upload_and_resume_analysis_fallback_mode(self):
        csrf = self.register_and_login()
        headers = {"X-CSRF-Token": csrf}

        # Reject spoofed PDF lacking magic header
        bad = self.client.post(
            "/api/resume/analyze",
            headers=headers,
            data={
                "resume_file": (io.BytesIO(b"NOT A PDF CONTENT"), "fake.pdf"),
                "job_description": "Python Flask MySQL Docker",
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(bad.status_code, 400)
        self.assertIn("PDF header", bad.get_json()["error"])

        # Valid minimal PDF upload with real text
        pdf_bytes = make_simple_pdf(
            "Prince Kumar Education B.Tech CSE Projects Python Flask MySQL JavaScript Git GitHub REST API "
            "Built 12 unit tests and REST endpoints."
        )
        ok = self.client.post(
            "/api/resume/analyze",
            headers=headers,
            data={
                "resume_file": (io.BytesIO(pdf_bytes), "prince_resume.pdf"),
                "target_role": "Backend Python Intern",
                "job_description": "Looking for Python, Flask, MySQL, Docker, and Kubernetes skills.",
            },
            content_type="multipart/form-data",
        )
        self.assertEqual(ok.status_code, 201)
        analysis = ok.get_json()["analysis"]
        self.assertEqual(analysis["analysis_mode"], "rule-based-fallback")
        self.assertIn("Python", analysis["matched_skills"])
        self.assertIn("Flask", analysis["matched_skills"])
        self.assertIn("MySQL", analysis["matched_skills"])
        self.assertIn("Docker", analysis["missing_skills"])
        self.assertGreater(analysis["match_score"], 0)
        self.assertTrue(analysis["score_explanation"])

        # Saved profile PDF download works
        dl = self.client.get("/resume/download")
        self.assertEqual(dl.status_code, 200)
        self.assertTrue(dl.data.startswith(b"%PDF-"))

        # History endpoint & delete
        hist = self.client.get("/api/resume/analyses").get_json()["analyses"]
        self.assertEqual(len(hist), 1)
        self.assertEqual(self.client.delete(f"/api/resume/analyses/{analysis['id']}", headers=headers).status_code, 200)
