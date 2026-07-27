import logging
from typing import Optional

from .. import database as db

log = logging.getLogger("forgekit.collab")


class CollaborationService:
    async def create_user(self, username: str, email: str, role: str = "developer") -> dict:
        existing = await db.get_user_by_username(username)
        if existing:
            return {"error": "Username already exists"}
        return await db.create_user(username, email, role)

    async def get_user(self, user_id: str) -> Optional[dict]:
        return await db.get_user(user_id)

    async def list_users(self) -> list[dict]:
        return await db.list_users()

    async def share_session(self, session_id: str, user_id: str, permission: str = "read") -> dict:
        session = await db.get_session(session_id)
        if not session:
            return {"error": "Session not found"}
        user = await db.get_user(user_id)
        if not user:
            return {"error": "User not found"}
        if permission not in ("read", "write"):
            return {"error": "Permission must be 'read' or 'write'"}
        return await db.share_session(session_id, user_id, permission)

    async def get_shared_sessions(self, user_id: str) -> list[dict]:
        return await db.get_shared_sessions(user_id)

    async def add_comment(self, file_path: str, line_number: int, content: str, author_id: str) -> dict:
        user = await db.get_user(author_id)
        if not user:
            return {"error": "Author not found"}
        return await db.add_comment(file_path, line_number, content, author_id)

    async def get_comments(self, file_path: str = None) -> list[dict]:
        return await db.get_comments(file_path)

    async def resolve_comment(self, comment_id: int) -> dict:
        result = await db.resolve_comment(comment_id)
        if not result:
            return {"error": "Comment not found"}
        return result

    async def create_project(self, name: str, description: str, owner_id: str) -> dict:
        user = await db.get_user(owner_id)
        if not user:
            return {"error": "Owner not found"}
        return await db.create_project(name, description, owner_id)

    async def list_projects(self) -> list[dict]:
        return await db.list_projects()

    async def get_project(self, project_id: str) -> Optional[dict]:
        return await db.get_project(project_id)


collab = CollaborationService()
