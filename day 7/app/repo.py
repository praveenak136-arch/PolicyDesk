"""Repository queries: parameterised SQL, tenant isolation, and tamper-evident audit."""

import hashlib
import json
import sqlite3

from app.domain import Chunk, User


def _access_filter(user: User) -> tuple[str, list[str]]:
    """SQL condition that limits documents to what this user may read."""
    if user.role == "admin":
        return "d.tenant_id = ?", [user.tenant_id]
    departments = sorted(user.readable_departments())
    marks = ",".join("?" for _ in departments)  # only placeholders go into SQL
    return f"d.tenant_id = ? AND d.department IN ({marks})", [user.tenant_id, *departments]


def _row_to_user(row: sqlite3.Row) -> User:
    departments = frozenset(d for d in row["departments"].split(",") if d)
    return User(row["id"], row["tenant_id"], row["email"], row["role"], departments)


def _audit_hash(
    prev_hash: str,
    tenant_id: str,
    actor_id: str,
    action: str,
    detail: str,
    created_at: float,
) -> str:
    payload = json.dumps([prev_hash, tenant_id, actor_id, action, detail, created_at])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def add_tenant(conn: sqlite3.Connection, tenant_id: str, name: str) -> None:
    conn.execute(
        "INSERT INTO tenants (id, name) VALUES (?, ?) "
        "ON CONFLICT (id) DO UPDATE SET name = excluded.name",
        (tenant_id, name),
    )


def add_user(conn: sqlite3.Connection, user: User, password_hash: str) -> None:
    departments = ",".join(sorted(user.departments))
    conn.execute(
        "INSERT INTO users (id, tenant_id, email, password_hash, role, departments) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (user.id, user.tenant_id, user.email, password_hash, user.role, departments),
    )


def get_user(conn: sqlite3.Connection, user_id: str) -> User | None:
    row = conn.execute(
        "SELECT id, tenant_id, email, role, departments FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()
    return _row_to_user(row) if row else None


def get_login_row(conn: sqlite3.Connection, email: str) -> tuple[User, sqlite3.Row] | None:
    row = conn.execute(
        "SELECT id, tenant_id, email, password_hash, role, departments, "
        "failed_logins, locked_until FROM users WHERE lower(email) = lower(?)",
        (email,),
    ).fetchone()
    return (_row_to_user(row), row) if row else None


def set_login_state(
    conn: sqlite3.Connection, user_id: str, failed: int, locked_until: float
) -> None:
    conn.execute(
        "UPDATE users SET failed_logins = ?, locked_until = ? WHERE id = ?",
        (failed, locked_until, user_id),
    )


def list_documents(conn: sqlite3.Connection, user: User) -> list[sqlite3.Row]:
    where, params = _access_filter(user)
    return conn.execute(
        f"SELECT d.id, d.title, d.department, d.version, d.updated_at "
        f"FROM documents d WHERE {where} ORDER BY d.title",
        params,
    ).fetchall()


def readable_chunks(conn: sqlite3.Connection, user: User, embed_model: str) -> list[Chunk]:
    where, params = _access_filter(user)
    rows = conn.execute(
        f"SELECT c.id, c.doc_id, d.title, d.department, c.section, c.text, c.embedding "
        f"FROM chunks c JOIN documents d "
        f"ON d.tenant_id = c.tenant_id AND d.id = c.doc_id "
        f"WHERE {where} AND c.embed_model = ? ORDER BY c.id",
        [*params, embed_model],
    ).fetchall()
    return [
        Chunk(
            row["id"],
            row["doc_id"],
            row["title"],
            row["department"],
            row["section"],
            row["text"],
            tuple(json.loads(row["embedding"])),
        )
        for row in rows
    ]


def corpus_version(conn: sqlite3.Connection, tenant_id: str) -> str:
    rows = conn.execute(
        "SELECT id, version, content_hash FROM documents WHERE tenant_id = ? ORDER BY id",
        (tenant_id,),
    ).fetchall()
    payload = json.dumps([(r["id"], r["version"], r["content_hash"]) for r in rows])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def add_audit(
    conn: sqlite3.Connection,
    tenant_id: str,
    actor_id: str,
    action: str,
    detail: str,
    now: float,
) -> None:
    prev = conn.execute("SELECT hash FROM audit_log ORDER BY seq DESC LIMIT 1").fetchone()
    prev_hash = prev["hash"] if prev else "start"
    row_hash = _audit_hash(prev_hash, tenant_id, actor_id, action, detail, now)
    conn.execute(
        "INSERT INTO audit_log "
        "(tenant_id, actor_id, action, detail, created_at, prev_hash, hash) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (tenant_id, actor_id, action, detail, now, prev_hash, row_hash),
    )


def verify_audit_chain(conn: sqlite3.Connection) -> bool:
    rows = conn.execute(
        "SELECT tenant_id, actor_id, action, detail, created_at, prev_hash, hash "
        "FROM audit_log ORDER BY seq ASC"
    ).fetchall()
    prev_hash = "start"
    for row in rows:
        if row["prev_hash"] != prev_hash:
            return False
        expected = _audit_hash(
            prev_hash,
            row["tenant_id"],
            row["actor_id"],
            row["action"],
            row["detail"],
            row["created_at"],
        )
        if row["hash"] != expected:
            return False
        prev_hash = row["hash"]
    return True
