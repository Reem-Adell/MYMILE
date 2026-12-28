"""
PostgreSQL-specific behaviour of app/core/database.py.

The SQL translation tests always run. The live tests run only when
MYMILE_TEST_DATABASE_URL points at a DISPOSABLE PostgreSQL database (e.g. a
temporary Neon branch); they never use DATABASE_URL.
"""
import os
import sqlite3
import threading
import unittest
import uuid
from unittest import mock

from tests import _env  # noqa: F401  (must come before any `app.*` import)

from app.core import database

TEST_URL = os.environ.get("MYMILE_TEST_DATABASE_URL")


class TranslateTest(unittest.TestCase):

    def test_placeholders_skip_literals_and_percent_is_escaped(self):
        self.assertEqual(database._translate("SELECT '?' WHERE a = ? AND b LIKE 'x%'"),
                         "SELECT '?' WHERE a = %s AND b LIKE 'x%%'")

    def test_upserts(self):
        self.assertTrue(database._translate("INSERT OR IGNORE INTO t (a) VALUES (?)")
                        .endswith("VALUES (%s) ON CONFLICT DO NOTHING"))
        self.assertEqual(database._translate("INSERT OR REPLACE INTO t (k, v) VALUES (?,?)"),
                         "INSERT INTO t (k, v) VALUES (%s,%s) ON CONFLICT (k) DO UPDATE SET v = EXCLUDED.v")

    def test_missing_url_never_falls_back_to_sqlite(self):
        with mock.patch.object(database, "POSTGRES_URL", ""), mock.patch.object(database, "_pool", None):
            with self.assertRaises(RuntimeError):
                database.connect()


@unittest.skipUnless(TEST_URL, "MYMILE_TEST_DATABASE_URL is not set")
class LivePostgresTest(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        for name, value in (("POSTGRES_URL", TEST_URL), ("_pool", None)):
            patcher = mock.patch.object(database, name, value)
            patcher.start()
            cls.addClassCleanup(patcher.stop)
        cls.addClassCleanup(lambda: database._get_pool().close())
        from app.api.routes import auth
        auth._init_db()
        auth._init_db()  # idempotent

    def setUp(self):
        self.uid = f"usr-{uuid.uuid4().hex}"
        with database.connect() as conn:
            self._insert_user(conn, self.uid)

    def _insert_user(self, conn, uid):
        conn.execute("INSERT INTO users (id, name, email, hashed_password, plan, created_at) VALUES (?,?,?,?,?,?)",
                     (uid, "T", f"{uid}@example.com", "x", "free", "2026-01-01T00:00:00+00:00"))

    def _insert_payment(self, conn, user_id, order_id=None):
        conn.execute("INSERT INTO payments (order_id, user_id, amount, currency, status, created_at) "
                     "VALUES (?,?,?,?,?,?)", (order_id or uuid.uuid4().hex, user_id, "9.00", "USD", "CREATED", "t"))

    def _user_exists(self, uid):
        with database.connect() as conn:
            return conn.execute("SELECT 1 FROM users WHERE id = ?", (uid,)).fetchone() is not None

    def test_row_access(self):
        with database.connect() as conn:
            row = conn.execute("SELECT id, premium_until FROM users WHERE id = ?", (self.uid,)).fetchone()
        self.assertEqual((row[0], row["id"], row["premium_until"], row.keys()),
                         (self.uid, self.uid, None, ["id", "premium_until"]))

    def test_unique_and_foreign_keys_raise_sqlite_integrity_error(self):
        with self.assertRaises(sqlite3.IntegrityError), database.connect() as conn:
            self._insert_user(conn, self.uid)
        with self.assertRaises(sqlite3.IntegrityError), database.connect() as conn:
            self._insert_payment(conn, "no-such-user")

    def test_exception_or_close_without_commit_rolls_back(self):
        first, second = f"usr-{uuid.uuid4().hex}", f"usr-{uuid.uuid4().hex}"
        with self.assertRaises(ValueError), database.connect() as conn:
            self._insert_user(conn, first)
            raise ValueError
        conn = database.connect()
        self._insert_user(conn, second)
        conn.close()
        self.assertFalse(self._user_exists(first) or self._user_exists(second))

    def test_swallowed_error_cannot_be_committed_silently(self):
        with self.assertRaises(sqlite3.OperationalError), database.connect() as conn:
            try:
                self._insert_user(conn, self.uid)
            except sqlite3.IntegrityError:
                pass

    def test_writers_are_serialized(self):
        holder = database.connect()
        holder.isolation_level = None
        holder.execute("BEGIN IMMEDIATE")
        done = threading.Event()

        def write():
            with database.connect() as conn:
                conn.execute("UPDATE users SET name = 'U' WHERE id = ?", (self.uid,))
            done.set()

        thread = threading.Thread(target=write)
        thread.start()
        self.assertFalse(done.wait(1.5), "a second writer must wait")
        holder.execute("COMMIT")
        holder.close()
        thread.join(15)
        self.assertTrue(done.is_set())


if __name__ == "__main__":
    unittest.main()
