"""Applications CRUD, search, filtering, CSV export, and SQLi safety tests."""

from __future__ import annotations

from tests.base import CareerPilotTestCase


class TestApplications(CareerPilotTestCase):
    def test_applications_crud_filter_and_export(self):
        csrf = self.register_and_login()
        headers = {"X-CSRF-Token": csrf}

        # CSRF required
        unauth = self.client.post("/api/applications", json={"company_name": "X", "job_role": "Y"})
        self.assertEqual(unauth.status_code, 403)

        # Create
        res = self.client.post(
            "/api/applications",
            headers=headers,
            json={
                "company_name": "Acme Cloud",
                "job_role": "Backend Intern",
                "application_type": "Internship",
                "location": "Remote",
                "application_date": "2026-12-20",
                "status": "Applied",
                "interview_date": "2026-12-30T14:00",
                "notes": "Prepare Flask and SQL",
            },
        )
        self.assertEqual(res.status_code, 201)
        app_id = res.get_json()["application"]["id"]

        # Update
        upd = self.client.put(
            f"/api/applications/{app_id}",
            headers=headers,
            json={"status": "Shortlisted"},
        )
        self.assertEqual(upd.status_code, 200)
        self.assertEqual(upd.get_json()["application"]["status"], "Shortlisted")

        # Filter & search
        found = self.client.get("/api/applications?status=Shortlisted&search=Acme").get_json()["applications"]
        self.assertEqual(len(found), 1)
        empty = self.client.get("/api/applications?status=Rejected").get_json()["applications"]
        self.assertEqual(len(empty), 0)

        # SQL injection string treated safely as literal search
        sqli = self.client.get("/api/applications?search=' OR 1=1 --").get_json()["applications"]
        self.assertEqual(len(sqli), 0)

        # CSV export
        csv_resp = self.client.get("/api/applications/export")
        self.assertEqual(csv_resp.status_code, 200)
        self.assertIn("Acme Cloud", csv_resp.get_data(as_text=True))

        # Delete
        self.assertEqual(self.client.delete(f"/api/applications/{app_id}", headers=headers).status_code, 200)
        self.assertEqual(len(self.client.get("/api/applications").get_json()["applications"]), 0)

    def test_cross_user_isolation(self):
        csrf_a = self.register_and_login("Alice", "alice@test.edu", "Alice1234")
        res = self.client.post(
            "/api/applications",
            headers={"X-CSRF-Token": csrf_a},
            json={"company_name": "Secret Corp", "job_role": "AI Intern", "application_date": "2026-12-20"},
        )
        alice_id = res.get_json()["application"]["id"]
        self.client.post("/auth/logout", data={"csrf_token": csrf_a})

        csrf_b = self.register_and_login("Bob", "bob@test.edu", "Bob12345")
        headers_b = {"X-CSRF-Token": csrf_b}
        self.assertEqual(len(self.client.get("/api/applications").get_json()["applications"]), 0)
        self.assertEqual(self.client.put(f"/api/applications/{alice_id}", headers=headers_b, json={"status": "Selected"}).status_code, 404)
        self.assertEqual(self.client.delete(f"/api/applications/{alice_id}", headers=headers_b).status_code, 404)
