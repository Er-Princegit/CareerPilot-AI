"""Interview prep, skill tracker, learning logs, analytics, and profile tests."""

from __future__ import annotations

from tests.base import CareerPilotTestCase


class TestInterviewsSkillsAnalytics(CareerPilotTestCase):
    def test_interviews_questions_and_sessions(self):
        csrf = self.register_and_login()
        headers = {"X-CSRF-Token": csrf}

        gen = self.client.post(
            "/api/interviews/generate",
            headers=headers,
            json={"category": "Technical", "difficulty": "Medium", "count": 3},
        )
        self.assertEqual(gen.status_code, 201)
        questions = gen.get_json()["questions"]
        self.assertEqual(len(questions), 3)
        self.assertEqual(gen.get_json()["analysis_mode"], "rule-based-fallback")

        qid = questions[0]["id"]
        saved = self.client.patch(f"/api/interviews/questions/{qid}/save", headers=headers)
        self.assertEqual(saved.get_json()["is_saved"], 1)

        # Mock JD generation
        jd_gen = self.client.post(
            "/api/interviews/generate",
            headers=headers,
            json={"category": "Job Description", "job_description": "Need Python, Flask, MySQL, DSA", "count": 3},
        )
        self.assertEqual(jd_gen.status_code, 201)

        # Record session
        sess = self.client.post(
            "/api/interviews/sessions",
            headers=headers,
            json={"session_title": "Mock Tech Round", "category": "Technical", "score": 82, "duration_minutes": 40},
        )
        self.assertEqual(sess.status_code, 201)
        self.assertEqual(len(self.client.get("/api/interviews/sessions").get_json()["sessions"]), 1)

    def test_skills_recommendations_analytics_and_profile(self):
        csrf = self.register_and_login()
        headers = {"X-CSRF-Token": csrf}

        # Add skill + duplicate rejection
        sk = self.client.post(
            "/api/skills",
            headers=headers,
            json={"skill_name": "Python", "category": "Languages", "progress": 70, "target_level": 90, "priority": "High"},
        )
        self.assertEqual(sk.status_code, 201)
        sid = sk.get_json()["skill"]["id"]

        dup = self.client.post("/api/skills", headers=headers, json={"skill_name": "python"})
        self.assertEqual(dup.status_code, 409)

        # Log learning progress
        lp = self.client.post(
            "/api/skills/progress",
            headers=headers,
            json={"skill_id": sid, "topic": "Decorators & Generators", "hours_spent": 2.5},
        )
        self.assertEqual(lp.status_code, 201)

        skills_payload = self.client.get("/api/skills").get_json()
        self.assertEqual(len(skills_payload["skills"]), 1)
        self.assertGreaterEqual(len(skills_payload["recommendations"]), 1)

        # Load sample data endpoint
        sample = self.client.post("/api/sample-data", headers=headers)
        self.assertEqual(sample.status_code, 201)

        # Analytics returns real aggregated values
        an = self.client.get("/api/analytics").get_json()
        self.assertGreater(sum(an["application_status"]["values"]), 0)
        self.assertGreater(an["weekly_prep"]["total_hours"], 0)
        self.assertGreater(len(an["skills"]["labels"]), 0)
        self.assertGreater(len(an["interviews"]["scores"]), 0)

        # Profile update
        upd = self.client.put(
            "/api/profile",
            headers=headers,
            json={
                "full_name": "Prince Kumar",
                "college": "Engineering College",
                "degree": "B.Tech",
                "branch": "CSE",
                "graduation_year": 2027,
                "cgpa": 8.4,
                "github_url": "https://github.com/Er-Princegit",
            },
        )
        self.assertEqual(upd.status_code, 200)
        prof = self.client.get("/api/profile").get_json()
        self.assertEqual(prof["profile"]["github_url"], "https://github.com/Er-Princegit")
