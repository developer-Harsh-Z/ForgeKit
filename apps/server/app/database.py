import json
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Optional

import asyncpg

log = logging.getLogger("forgekit.db")

_pool: Optional[asyncpg.Pool] = None

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "user": "postgres",
    "password": "postgres",
    "database": "forgekit",
}


async def _connect(database: str = "forgekit", **overrides) -> asyncpg.Connection:
    cfg = {**DB_CONFIG, **overrides, "database": database}
    return await asyncpg.connect(**cfg)


async def init_db() -> bool:
    global _pool
    try:
        try:
            conn = await _connect("forgekit")
        except asyncpg.InvalidCatalogNameError:
            conn = await _connect("postgres")
            await conn.execute("CREATE DATABASE forgekit")
            await conn.close()
            conn = await _connect("forgekit")

        await _create_tables(conn)
        await conn.close()

        _pool = await asyncpg.create_pool(**DB_CONFIG, min_size=2, max_size=10)
        log.info("PostgreSQL connected and tables created")
        return True
    except Exception as e:
        log.warning("PostgreSQL unavailable: %s", e)
        _pool = None
        return False


async def _create_tables(conn: asyncpg.Connection):
    await conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            username VARCHAR(255) UNIQUE NOT NULL,
            email VARCHAR(255) UNIQUE NOT NULL,
            role VARCHAR(20) NOT NULL DEFAULT 'developer' CHECK (role IN ('admin', 'developer', 'viewer')),
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """)

    await conn.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            name VARCHAR(255) NOT NULL,
            description TEXT DEFAULT '',
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            owner_id UUID REFERENCES users(id) ON DELETE SET NULL
        )
    """)

    await conn.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            summary TEXT DEFAULT '',
            agents_used JSONB DEFAULT '[]'::jsonb
        )
    """)

    await conn.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id SERIAL PRIMARY KEY,
            session_id UUID NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
            role VARCHAR(20) NOT NULL,
            content TEXT NOT NULL,
            agent VARCHAR(100) DEFAULT '',
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            metadata JSONB DEFAULT '{}'::jsonb
        )
    """)

    await conn.execute("""
        CREATE TABLE IF NOT EXISTS file_operations (
            id SERIAL PRIMARY KEY,
            session_id UUID NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
            action VARCHAR(50) NOT NULL,
            path TEXT NOT NULL,
            description TEXT DEFAULT '',
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """)

    await conn.execute("""
        CREATE TABLE IF NOT EXISTS comments (
            id SERIAL PRIMARY KEY,
            file_path TEXT NOT NULL,
            line_number INTEGER NOT NULL,
            content TEXT NOT NULL,
            author_id UUID REFERENCES users(id) ON DELETE SET NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            resolved BOOLEAN NOT NULL DEFAULT FALSE
        )
    """)

    await conn.execute("""
        CREATE TABLE IF NOT EXISTS shared_sessions (
            id SERIAL PRIMARY KEY,
            session_id UUID NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
            user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            permission VARCHAR(10) NOT NULL DEFAULT 'read' CHECK (permission IN ('read', 'write')),
            UNIQUE(session_id, user_id)
        )
    """)


def get_pool() -> Optional[asyncpg.Pool]:
    return _pool


def _row_to_dict(row: asyncpg.Record) -> dict:
    d = dict(row)
    for k, v in d.items():
        if isinstance(v, uuid.UUID):
            d[k] = str(v)
        elif isinstance(v, datetime):
            d[k] = v.isoformat()
    return d


async def _fetchrow(sql: str, *args) -> Optional[dict]:
    if not _pool:
        return None
    async with _pool.acquire() as conn:
        row = await conn.fetchrow(sql, *args)
        return _row_to_dict(row) if row else None


async def _fetch(sql: str, *args) -> list[dict]:
    if not _pool:
        return []
    async with _pool.acquire() as conn:
        rows = await conn.fetch(sql, *args)
        return [_row_to_dict(r) for r in rows]


async def _execute(sql: str, *args) -> str:
    if not _pool:
        return ""
    async with _pool.acquire() as conn:
        return await conn.execute(sql, *args)


# ---------------------------------------------------------------------------
# Users CRUD
# ---------------------------------------------------------------------------

async def create_user(username: str, email: str, role: str = "developer") -> dict:
    return await _fetchrow(
        "INSERT INTO users (username, email, role) VALUES ($1, $2, $3) RETURNING *",
        username, email, role,
    ) or {}


async def get_user(user_id: str) -> Optional[dict]:
    return await _fetchrow("SELECT * FROM users WHERE id = $1", uuid.UUID(user_id))


async def get_user_by_username(username: str) -> Optional[dict]:
    return await _fetchrow("SELECT * FROM users WHERE username = $1", username)


async def list_users() -> list[dict]:
    return await _fetch("SELECT * FROM users ORDER BY created_at DESC")


# ---------------------------------------------------------------------------
# Projects CRUD
# ---------------------------------------------------------------------------

async def create_project(name: str, description: str, owner_id: str) -> dict:
    return await _fetchrow(
        "INSERT INTO projects (name, description, owner_id) VALUES ($1, $2, $3) RETURNING *",
        name, description, uuid.UUID(owner_id),
    ) or {}


async def get_project(project_id: str) -> Optional[dict]:
    return await _fetchrow("SELECT * FROM projects WHERE id = $1", uuid.UUID(project_id))


async def list_projects() -> list[dict]:
    return await _fetch("SELECT * FROM projects ORDER BY created_at DESC")


# ---------------------------------------------------------------------------
# Sessions CRUD
# ---------------------------------------------------------------------------

async def create_session(project_id: str = None, summary: str = "", agents_used: list = None) -> dict:
    return await _fetchrow(
        "INSERT INTO sessions (project_id, summary, agents_used) VALUES ($1, $2, $3) RETURNING *",
        uuid.UUID(project_id) if project_id else None,
        summary,
        json.dumps(agents_used or []),
    ) or {}


async def get_session(session_id: str) -> Optional[dict]:
    return await _fetchrow("SELECT * FROM sessions WHERE id = $1", uuid.UUID(session_id))


async def update_session(session_id: str, summary: str = None, agents_used: list = None) -> Optional[dict]:
    sets = ["updated_at = NOW()"]
    args = []
    idx = 1
    if summary is not None:
        sets.append(f"summary = ${idx}")
        args.append(summary)
        idx += 1
    if agents_used is not None:
        sets.append(f"agents_used = ${idx}")
        args.append(json.dumps(agents_used))
        idx += 1
    args.append(uuid.UUID(session_id))
    return await _fetchrow(
        f"UPDATE sessions SET {', '.join(sets)} WHERE id = ${idx} RETURNING *", *args
    )


# ---------------------------------------------------------------------------
# Messages CRUD
# ---------------------------------------------------------------------------

async def add_message(session_id: str, role: str, content: str, agent: str = "", metadata: dict = None) -> dict:
    return await _fetchrow(
        "INSERT INTO messages (session_id, role, content, agent, metadata) VALUES ($1, $2, $3, $4, $5) RETURNING *",
        uuid.UUID(session_id), role, content, agent, json.dumps(metadata or {}),
    ) or {}


async def get_messages(session_id: str, limit: int = 100) -> list[dict]:
    return await _fetch(
        "SELECT * FROM messages WHERE session_id = $1 ORDER BY created_at ASC LIMIT $2",
        uuid.UUID(session_id), limit,
    )


# ---------------------------------------------------------------------------
# File Operations CRUD
# ---------------------------------------------------------------------------

async def add_file_operation(session_id: str, action: str, path: str, description: str = "") -> dict:
    return await _fetchrow(
        "INSERT INTO file_operations (session_id, action, path, description) VALUES ($1, $2, $3, $4) RETURNING *",
        uuid.UUID(session_id), action, path, description,
    ) or {}


async def get_file_operations(session_id: str) -> list[dict]:
    return await _fetch(
        "SELECT * FROM file_operations WHERE session_id = $1 ORDER BY created_at ASC",
        uuid.UUID(session_id),
    )


# ---------------------------------------------------------------------------
# Comments CRUD
# ---------------------------------------------------------------------------

async def add_comment(file_path: str, line_number: int, content: str, author_id: str) -> dict:
    return await _fetchrow(
        "INSERT INTO comments (file_path, line_number, content, author_id) VALUES ($1, $2, $3, $4) RETURNING *",
        file_path, line_number, content, uuid.UUID(author_id),
    ) or {}


async def get_comments(file_path: str = None) -> list[dict]:
    if file_path:
        return await _fetch(
            "SELECT * FROM comments WHERE file_path = $1 ORDER BY created_at DESC", file_path
        )
    return await _fetch("SELECT * FROM comments WHERE resolved = FALSE ORDER BY created_at DESC")


async def resolve_comment(comment_id: int) -> Optional[dict]:
    return await _fetchrow(
        "UPDATE comments SET resolved = TRUE WHERE id = $1 RETURNING *", comment_id
    )


# ---------------------------------------------------------------------------
# Shared Sessions CRUD
# ---------------------------------------------------------------------------

async def share_session(session_id: str, user_id: str, permission: str = "read") -> dict:
    return await _fetchrow(
        """INSERT INTO shared_sessions (session_id, user_id, permission)
           VALUES ($1, $2, $3)
           ON CONFLICT (session_id, user_id) DO UPDATE SET permission = $3
           RETURNING *""",
        uuid.UUID(session_id), uuid.UUID(user_id), permission,
    ) or {}


async def get_shared_sessions(user_id: str) -> list[dict]:
    return await _fetch(
        """SELECT ss.*, s.summary, s.agents_used, s.created_at as session_created_at
           FROM shared_sessions ss
           JOIN sessions s ON s.id = ss.session_id
           WHERE ss.user_id = $1
           ORDER BY ss.id DESC""",
        uuid.UUID(user_id),
    )
