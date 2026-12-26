"""Authentication, session, and CSRF protection tests."""

from __future__ import annotations

from tests.base import CareerPilotTestCase


class TestAuth(CareerPilotTestCase):
    def test_landing_and_protected_redirects(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        for route in ("/dashboard", "/applications", "/resume", "/interviews", "/skills", "/analytics", "/profile"):
            resp = self.client.get(route)
            self.assertEqual(resp.status_code, 302)
            self.assertIn("/auth/login", resp.headers["Location"])
        self.assertEqual(self.client.get("/api/dashboard").status_code, 401)

    def test_register_logout_login_flow(self):
        token = self.get_csrf("/auth/register")
        resp = self.client.post(
            "/auth/register",
            data={
                "csrf_token": token,
                "full_name": "Prince Kumar",
                "email": "prince@test.edu",
                "password": "Password99",
                "confirm_password": "Password99",
            },
            follow_redirects=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn("Welcome back, Prince", resp.get_data(as_text=True))

        # Logout requires CSRF
        self.assertEqual(self.client.post("/auth/logout").status_code, 302)
        dash_token = self.get_csrf("/dashboard")
        self.client.post("/auth/logout", data={"csrf_token": dash_token})
        self.assertEqual(self.client.get("/api/dashboard").status_code, 401)

        # Invalid password rejected
        login_token = self.get_csrf("/auth/login")
        bad = self.client.post(
            "/auth/login",
            data={"csrf_token": login_token, "email": "prince@test.edu", "password": "WrongPassword1"},
        )
        self.assertIn("Invalid email or password", bad.get_data(as_text=True))

        # Valid login works
        ok = self.client.post(
            "/auth/login",
            data={"csrf_token": login_token, "email": "prince@test.edu", "password": "Password99"},
            follow_redirects=False,
        )
        self.assertEqual(ok.status_code, 302)
        self.assertEqual(self.client.get("/api/dashboard").status_code, 200)

    def test_duplicate_email_and_weak_password_blocked(self):
        self.register_and_login(email="dup@test.edu")
        token = self.get_csrf("/dashboard")
        self.client.post("/auth/logout", data={"csrf_token": token})

        reg_token = self.get_csrf("/auth/register")
        resp = self.client.post(
            "/auth/register",
            data={
                "csrf_token": reg_token,
                "full_name": "Another User",
                "email": "dup@test.edu",
                "password": "short",
                "confirm_password": "mismatch",
            },
        )
        html = resp.get_data(as_text=True)
        self.assertIn("already exists", html)
        self.assertIn("at least 8 characters", html)
        self.assertIn("Passwords do not match", html)
