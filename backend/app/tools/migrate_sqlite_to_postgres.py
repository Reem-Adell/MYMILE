"""
Copy every table of the SQLite database into PostgreSQL (DATABASE_URL).

    cd backend
    venv\\Scripts\\python -m app.tools.migrate_sqlite_to_postgres [path\\to\\users.db]

Safety:
  * The SQLite file is opened read-only.
  * Schema, rows and verification run in ONE transaction: any error or mismatch
    rolls everything back.
  * Safe to rerun: if the target already has users, nothing is written. The run
    only reports how the target compares with the SQLite file.
  * Prints only table names and counts; never row values or credentials.

Run it BEFORE starting the backend on a new database (startup creates the demo user).
"""
import sqlite3
import sys
from pathlib import Path

from app.core import database


def _source_tables(src: sqlite3.Connection) -> list:
    """(name, CREATE sql) of every table, referenced tables first."""
    pending = dict(src.execute("SELECT name, sql FROM sqlite_master WHERE type = 'table' "
                               "AND name NOT LIKE 'sqlite_%' ORDER BY rowid").fetchall())
    ordered = []
    while pending:
        for name in list(pending):
            parents = {r[2] for r in src.execute(f'PRAGMA foreign_key_list("{name}")')} - {name}
            if not parents & set(pending):
                ordered.append((name, pending.pop(name)))
                break
        else:
            raise RuntimeError("circular foreign keys are not supported")
    return ordered


def _rows(conn, table: str, columns: list) -> set:
    return {tuple(r) for r in conn.execute(f"SELECT {', '.join(columns)} FROM {table}").fetchall()}


def migrate(src: sqlite3.Connection, dst) -> bool:
    """Returns True if every source row is in the target with identical values."""
    tables = _source_tables(src)
    dst.isolation_level = None
    dst.execute("BEGIN IMMEDIATE")
    already = (bool(database._column_names(dst, "users"))
               and dst.execute("SELECT COUNT(*) FROM users").fetchone()[0] > 0)
    if already:
        print("Target already has users: verifying only, nothing will be written.")
    else:
        for _, sql in tables:
            dst.execute(sql.replace("CREATE TABLE ", "CREATE TABLE IF NOT EXISTS ", 1))
        for (sql,) in src.execute("SELECT sql FROM sqlite_master WHERE type = 'index' AND sql IS NOT NULL"):
            dst.execute(sql.replace("INDEX ", "INDEX IF NOT EXISTS ", 1))
        database.migrate(dst)

    ok = True
    print(f"{'table':<26}{'sqlite':>8}{'postgres':>10}  values")
    for table, _ in tables:
        columns = [r[1] for r in src.execute(f'PRAGMA table_info("{table}")')]
        source = src.execute(f"SELECT {', '.join(columns)} FROM {table}").fetchall()
        if not already:
            for start in range(0, len(source), 50):
                batch = source[start:start + 50]
                one = "(" + ", ".join("?" for _ in columns) + ")"
                dst.execute(f"INSERT INTO {table} ({', '.join(columns)}) VALUES " + ", ".join([one] * len(batch)),
                            tuple(value for row in batch for value in row))
        missing = {tuple(r) for r in source} - _rows(dst, table, columns)
        count = dst.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
        same = not missing and (already or count == len(source))
        ok = ok and same
        print(f"{table:<26}{len(source):>8}{count:>10}  {'match' if same else f'{len(missing)} missing or different'}")

    if not already:
        # Continue AUTOINCREMENT ids where SQLite would have.
        for table, seq in src.execute("SELECT name, seq FROM sqlite_sequence").fetchall():
            if seq:
                dst.execute("SELECT setval(pg_get_serial_sequence(?, 'id'), ?)", (table, seq))
        if not ok:
            dst.rollback()
            print("Verification failed: everything was rolled back.")
            return False
    dst.commit()
    return ok


def main() -> int:
    if not database.POSTGRES_URL:
        print("DATABASE_URL is not set (or MYMILE_DB_PATH selects SQLite); nothing done.")
        return 2
    path = Path(sys.argv[1] if len(sys.argv) > 1 else database.DEFAULT_DB_PATH).resolve()
    src = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    dst = database.connect()
    try:
        return 0 if migrate(src, dst) else 1
    finally:
        dst.close()
        src.close()


if __name__ == "__main__":
    sys.exit(main())
