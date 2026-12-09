"""SQLite connections, transactions, and idempotent schema migrations."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

MIGRATIONS = Path(__file__).parent / "migrations"


class Database:
    """Thread-safe SQLite wrapper with explicit read/write transaction boundaries."""

    def __init__(self, path: str) -> None:
        self.path = path
        if path != ":memory:" and not path.startswith("file:"):
            Path(path).parent.mkdir(parents=True, exist_ok=True)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(
            self.path, timeout=30, isolation_level=None, check_same_thread=False
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        if self.path != ":memory:":
            conn.execute("PRAGMA journal_mode = WAL")
        return conn

    @contextmanager
    def session(self, write: bool = False) -> Iterator[sqlite3.Connection]:
        """Commit if the block succeeds, roll back if it raises."""
        conn = self._connect()
        try:
            # IMMEDIATE takes the write lock up front so two writers cannot deadlock.
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield conn
            conn.execute("COMMIT")
        except BaseException:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
        finally:
            conn.close()

    def migrate(self) -> list[str]:
        """Apply any pending SQL migration scripts once inside a transaction."""
        applied: list[str] = []
        with self.session(write=True) as conn:
            conn.execute("CREATE TABLE IF NOT EXISTS schema_version (name TEXT PRIMARY KEY)")
            seen = {
                row["name"]
                for row in conn.execute("SELECT name FROM schema_version").fetchall()
            }
            for script in sorted(MIGRATIONS.glob("*.sql")):
                if script.name in seen:
                    continue
                sql = script.read_text(encoding="utf-8")
                buf = ""
                for line in sql.splitlines(keepends=True):
                    if line.lstrip().startswith("--"):
                        continue
                    buf += line
                    if sqlite3.complete_statement(buf) and buf.strip():
                        conn.execute(buf)
                        buf = ""
                if buf.strip():
                    conn.execute(buf)
                conn.execute("INSERT INTO schema_version (name) VALUES (?)", (script.name,))
                applied.append(script.name)
        return applied
