import os
import json
from pathlib import Path
from typing import Generator

WORKSPACE_ROOT = Path(os.environ.get("FORGEKIT_WORKSPACE", Path(__file__).parent.parent.parent.parent / "workspace"))


class FileManager:
    def __init__(self):
        self._root = WORKSPACE_ROOT
        self._root.mkdir(parents=True, exist_ok=True)
        self._listeners: list = []

    @property
    def root(self) -> Path:
        return self._root

    def list_files(self) -> dict[str, str]:
        files = {}
        for path in self._root.rglob("*"):
            if path.is_file():
                rel = path.relative_to(self._root).as_posix()
                if any(skip in rel for skip in [".git", "node_modules", "__pycache__", ".venv"]):
                    continue
                try:
                    files[rel] = path.read_text(encoding="utf-8", errors="replace")
                except Exception:
                    files[rel] = ""
        return files

    def read_file(self, path: str) -> str:
        full = self._root / path
        if not full.exists():
            return ""
        return full.read_text(encoding="utf-8", errors="replace")

    def write_file(self, path: str, content: str) -> dict:
        full = self._root / path
        full.parent.mkdir(parents=True, exist_ok=True)
        existed = full.exists()
        full.write_text(content, encoding="utf-8")
        return {
            "action": "updated" if existed else "created",
            "path": path,
            "size": len(content),
        }

    def delete_file(self, path: str) -> dict:
        full = self._root / path
        if full.exists():
            full.unlink()
            return {"action": "deleted", "path": path}
        return {"action": "not_found", "path": path}

    def create_directory(self, path: str) -> dict:
        full = self._root / path
        full.mkdir(parents=True, exist_ok=True)
        return {"action": "directory_created", "path": path}

    def apply_operations(self, operations: list[dict]) -> list[dict]:
        results = []
        for op in operations:
            action = op.get("action", "create")
            path = op.get("path", "")
            content = op.get("content", "")

            if action in ("create", "write"):
                r = self.write_file(path, content)
            elif action == "delete":
                r = self.delete_file(path)
            elif action == "mkdir":
                r = self.create_directory(path)
            elif action == "update":
                r = self.write_file(path, content)
            else:
                r = {"action": "unknown", "path": path}

            results.append(r)
        return results


fm = FileManager()
