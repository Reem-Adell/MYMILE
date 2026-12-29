"""Hackathon demo Premium activation: POST /api/subscriptions/activate-demo."""
from tests import _env  # noqa: F401  (must come before any `app.*` import)

import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from unittest import mock

from fastapi.testclient import TestClient

from app.core import database, premium
from app.main import app

URL = "/api/subscriptions/activate-demo"
NOW = datetime(2026, 12, 1, 12, 0, 0, tzinfo=timezone.utc)
UNTIL = "2026-12-31T12:00:00+00:00"  # PREMIUM_DURATION_DAYS = 30
PREMIUM_ONLY = "/api/hotels/offers"
OFFER_PARAMS = {"property_token": "t", "destination": "Cairo", "check_in": "2027-01-01",
                "check_out": "2027-01-03", "adults": 1}


class DemoPremiumTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        _env.ensure_isolated_db()

    def setUp(self):
        self.api = TestClient(app)
        self._freeze(NOW)
        self.a, self.b = self._register(), self._register()

    def _freeze(self, now):
        patcher = mock.patch.object(premium, "utc_now", return_value=now)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _register(self):
        body = {"email": f"{uuid.uuid4().hex}@test.example", "password": "password123"}
        data = self.api.post("/api/auth/register", json={**body, "name": "T"}).json()
        return {**body, "id": data["user"]["id"], "headers": {"Authorization": f"Bearer {data['access_token']}"}}

    def _me(self, user):
        return self.api.get("/api/auth/me", headers=user["headers"]).json()

    def _offers_status(self, headers):
        return self.api.get(PREMIUM_ONLY, params=OFFER_PARAMS, headers=headers).status_code

    def test_free_user_activates_and_premium_survives_a_new_login(self):
        self.assertEqual(self._me(self.a)["plan"], "free")
        r = self.api.post(URL, headers=self.a["headers"])
        self.assertEqual((r.status_code, r.json()), (200, {
            "plan": "premium", "premium_until": UNTIL, "already_active": False}))
        self.assertEqual((self._me(self.a)["plan"], self._me(self.a)["premium_until"]), ("premium", UNTIL))
        login = self.api.post("/api/auth/login", json={"email": self.a["email"], "password": self.a["password"]})
        self.assertEqual((login.json()["user"]["plan"], login.json()["user"]["premium_until"]), ("premium", UNTIL))

    def test_requires_a_valid_login(self):
        for headers in ({}, {"Authorization": "Bearer invalid"}, {"Authorization": "Basic x"}):
            self.assertEqual(self.api.post(URL, headers=headers).status_code, 401)

    def test_cannot_activate_another_user_or_choose_terms(self):
        r = self.api.post(URL, headers=self.a["headers"], params={"user_id": self.b["id"]},
                          json={"user_id": self.b["id"], "email": self.b["email"], "id": self.b["id"],
                                "plan": "premium", "premium_until": "2099-01-01T00:00:00+00:00", "duration_days": 9999})
        self.assertEqual(r.json()["premium_until"], UNTIL)
        self.assertEqual(self._me(self.a)["plan"], "premium")
        self.assertEqual((self._me(self.b)["plan"], self._me(self.b)["premium_until"]), ("free", None))

    def test_premium_gate_opens_only_for_the_activated_user(self):
        self.assertEqual(self._offers_status(self.a["headers"]), 403)
        self.api.post(URL, headers=self.a["headers"])
        self.assertNotIn(self._offers_status(self.a["headers"]), (401, 403))
        self.assertEqual(self._offers_status(self.b["headers"]), 403)
        self.assertEqual(self._offers_status({}), 403)

    def test_repeating_never_extends_and_expiry_still_applies(self):
        self.api.post(URL, headers=self.a["headers"])
        self._freeze(NOW + timedelta(days=10))
        r = self.api.post(URL, headers=self.a["headers"]).json()
        self.assertEqual((r["premium_until"], r["already_active"]), (UNTIL, True))
        self._freeze(NOW + timedelta(days=30))
        self.assertEqual(self._me(self.a)["plan"], "free")
        r = self.api.post(URL, headers=self.a["headers"]).json()
        self.assertEqual((r["premium_until"], r["already_active"]), ("2027-01-30T12:00:00+00:00", False))

    def test_simultaneous_requests_activate_once_and_create_no_payment(self):
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda _: self.api.post(URL, headers=self.a["headers"]).json(), range(4)))
        self.assertEqual([r["already_active"] for r in results].count(False), 1)
        self.assertEqual({r["premium_until"] for r in results}, {UNTIL})
        with database.connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM payments WHERE user_id = ?", (self.a["id"],)).fetchone()[0]
        self.assertEqual(count, 0)


if __name__ == "__main__":
    unittest.main()
