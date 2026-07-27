import json
import time
import uuid
from pathlib import Path
from typing import Optional
from .vector_store import vector_store

SESSION_DIR = Path(__file__).parent.parent.parent.parent / "data" / "sessions"


class SessionManager:
    def __init__(self):
        self._sessions: dict[str, dict] = {}
        SESSION_DIR.mkdir(parents=True, exist_ok=True)

    def create_session(self) -> str:
        session_id = str(uuid.uuid4())[:8]
        self._sessions[session_id] = {
            "id": session_id,
            "created_at": time.time(),
            "messages": [],
            "file_ops": [],
            "agents_used": [],
            "summary": "",
        }
        return session_id

    def get_session(self, session_id: str) -> Optional[dict]:
        if session_id in self._sessions:
            return self._sessions[session_id]
        path = SESSION_DIR / f"{session_id}.json"
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            self._sessions[session_id] = data
            return data
        return None

    def list_sessions(self) -> list[dict]:
        sessions = []
        for path in SESSION_DIR.glob("*.json"):
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                sessions.append({
                    "id": data["id"],
                    "created_at": data["created_at"],
                    "message_count": len(data.get("messages", [])),
                    "summary": data.get("summary", "")[:100],
                })
            except Exception:
                continue
        sessions.sort(key=lambda s: s["created_at"], reverse=True)
        return sessions

    async def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        agent: str = "",
        metadata: Optional[dict] = None,
    ):
        session = self.get_session(session_id)
        if not session:
            return

        msg = {
            "role": role,
            "content": content,
            "agent": agent,
            "timestamp": time.time(),
            **(metadata or {}),
        }
        session["messages"].append(msg)

        if agent and agent not in session["agents_used"]:
            session["agents_used"].append(agent)

        try:
            await vector_store.store_conversation(
                session_id=session_id,
                role=role,
                content=content,
                agent=agent,
                metadata=metadata,
            )
        except Exception:
            pass

    async def add_file_op(self, session_id: str, operation: dict):
        session = self.get_session(session_id)
        if not session:
            return
        session["file_ops"].append({**operation, "timestamp": time.time()})

    async def get_context(self, session_id: str, query: str, limit: int = 5) -> str:
        context_parts = []

        try:
            results = await vector_store.search_conversations(query, session_id=session_id, limit=limit)
            if results:
                context_parts.append("Relevant past messages:")
                for r in results:
                    agent = r.get("agent", "user")
                    context_parts.append(f"  [{agent}]: {r['text'][:200]}")
        except Exception:
            pass

        try:
            knowledge = await vector_store.search_knowledge(query, limit=3)
            if knowledge:
                context_parts.append("\nRelevant knowledge:")
                for k in knowledge:
                    context_parts.append(f"  [{k.get('entity_type', '?')}] {k.get('entity', '?')}: {k['text'][:200]}")
        except Exception:
            pass

        return "\n".join(context_parts) if context_parts else ""

    async def extract_knowledge(self, session_id: str):
        session = self.get_session(session_id)
        if not session or not session["messages"]:
            return

        summary_parts = []
        file_set = set()

        for msg in session["messages"]:
            if msg["role"] == "assistant" and msg.get("agent"):
                summary_parts.append(f"{msg['agent']}: {msg['content'][:200]}")

        for op in session.get("file_ops", []):
            file_set.add(op.get("path", ""))

        summary = "; ".join(summary_parts[:5])
        session["summary"] = summary

        if summary:
            try:
                await vector_store.store_knowledge(
                    entity=f"session_{session_id}",
                    entity_type="session",
                    content=summary,
                    source="session_memory",
                    metadata={
                        "agents": session.get("agents_used", []),
                        "files": list(file_set),
                    },
                )
            except Exception:
                pass

        for op in session.get("file_ops", []):
            path = op.get("path", "")
            if path:
                try:
                    await vector_store.store_knowledge(
                        entity=path,
                        entity_type="file",
                        content=f"File {op.get('action', 'created')}: {path}",
                        source="session_memory",
                    )
                except Exception:
                    pass

    def save_session(self, session_id: str):
        session = self.get_session(session_id)
        if session:
            path = SESSION_DIR / f"{session_id}.json"
            path.write_text(json.dumps(session, indent=2, default=str), encoding="utf-8")

    async def close_session(self, session_id: str):
        await self.extract_knowledge(session_id)
        self.save_session(session_id)


session_manager = SessionManager()
