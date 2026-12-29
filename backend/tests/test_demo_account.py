"""The demo account (public password) must only work in local development."""
from tests import _env  # noqa: F401  (must come before any `app.*` import)

import os
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

from app.api.routes import auth
from app.core import database
from app.core.config import Settings, settings
from app.main import app

DEMO = {"email": "alex@example.com", "password": "password123"}


class DemoAccountTest(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)

    def _login(self, body=DEMO):
        return self.client.post("/api/auth/login", json=body)

    def _me(self, token):
        return self.client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})

    def test_works_in_development(self):
        self.assertEqual(self._login().status_code, 200)

    def test_stored_account_and_old_tokens_are_blocked_in_production(self):
        token = self._login().json()["access_token"]
        self.assertEqual(self._me(token).status_code, 200)
        for name, value in (("ENVIRONMENT", "production"), ("ENVIRONMENT", ""), ("RENDER", "true"),
                            ("VERCEL", "1")):
            with self.subTest(name=name, value=value), mock.patch.object(settings, name, value):
                self.assertEqual(self._login().status_code, 401)
                self.assertEqual(self._me(token).status_code, 401)
                self.assertEqual(self.client.post("/api/auth/register", json={**DEMO, "name": "X"}).status_code, 409)

    def test_not_created_in_production(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp, \
                mock.patch.object(database, "DB_PATH", Path(tmp) / "new.db"), \
                mock.patch.object(settings, "ENVIRONMENT", "production"):
            auth._init_db()
            conn = database.connect()
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM users").fetchone()[0], 0)
            conn.close()

    def test_hosting_variables_override_environment_development(self):
        self.assertTrue(Settings().demo_account_enabled)  # local development
        for name in ("RENDER", "VERCEL"):
            with self.subTest(name=name), mock.patch.dict(os.environ, {"ENVIRONMENT": "development", name: "1"}):
                self.assertFalse(Settings().demo_account_enabled)

    def test_unset_environment_means_production(self):
        self.assertEqual(Settings.model_fields["ENVIRONMENT"].default, "production")

    def test_normal_users_are_unaffected_in_production(self):
        body = {"email": f"{uuid.uuid4().hex}@example.com", "password": "a-normal-password"}
        with mock.patch.object(settings, "ENVIRONMENT", "production"):
            self.assertEqual(self.client.post("/api/auth/register", json={**body, "name": "N"}).status_code, 201)
            login = self._login(body)
            self.assertEqual(login.status_code, 200)
            self.assertEqual(self._me(login.json()["access_token"]).status_code, 200)


if __name__ == "__main__":
    unittest.main()
