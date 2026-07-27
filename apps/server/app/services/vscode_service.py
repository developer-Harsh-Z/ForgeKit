import os
import shutil
import subprocess
import logging
from pathlib import Path

log = logging.getLogger("forgekit.vscode")

WORKSPACE = Path(r"C:\tmp\New folder\forgekit\apps\workspace")

EXTENSION_MAP = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".tsx": "typescriptreact",
    ".jsx": "javascriptreact",
    ".json": "json",
    ".md": "markdown",
    ".html": "html",
    ".css": "css",
    ".scss": "scss",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".rs": "rust",
    ".go": "go",
    ".java": "java",
    ".rb": "ruby",
    ".sh": "shellscript",
    ".sql": "sql",
    ".xml": "xml",
    ".c": "c",
    ".cpp": "cpp",
    ".h": "c",
}


def _has_vscode_cli() -> bool:
    return shutil.which("code") is not None


def _count_files(directory: Path) -> int:
    count = 0
    for _ in directory.rglob("*"):
        if _.is_file():
            count += 1
    return count


def _detect_languages(directory: Path) -> list[str]:
    langs = set()
    for f in directory.rglob("*"):
        if f.is_file() and f.suffix in EXTENSION_MAP:
            langs.add(EXTENSION_MAP[f.suffix])
    return sorted(langs)


class VSCodeService:
    def open_in_vscode(self, path: str = "") -> dict:
        target = str(WORKSPACE / path) if path else str(WORKSPACE)

        if not os.path.isdir(target):
            return {"success": False, "error": f"Directory not found: {target}"}

        if not _has_vscode_cli():
            browser_url = self._vscode_dev_url(path)
            return {
                "success": False,
                "error": "VS Code CLI not found. Install 'code' command or use vscode.dev.",
                "fallback_url": browser_url,
            }

        try:
            subprocess.Popen(
                ["code", target],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NO_PLATFORM if os.name == "nt" else 0,
            )
            return {"success": True, "method": "vscode_cli", "path": target}
        except Exception as e:
            log.error("Failed to launch VS Code: %s", e)
            return {
                "success": False,
                "error": str(e),
                "fallback_url": self._vscode_dev_url(path),
            }

    def open_in_browser(self, path: str = "") -> dict:
        url = self._vscode_dev_url(path)
        return {"success": True, "url": url}

    def get_workspace_info(self, path: str = "") -> dict:
        target = Path(WORKSPACE / path) if path else WORKSPACE

        if not target.is_dir():
            return {"error": f"Directory not found: {target}"}

        return {
            "path": str(target),
            "file_count": _count_files(target),
            "languages": _detect_languages(target),
            "vscode_cli_available": _has_vscode_cli(),
        }

    @staticmethod
    def _vscode_dev_url(path: str = "") -> str:
        suffix = f"/{path}" if path else ""
        return f"https://vscode.dev{suffix}"


vscode = VSCodeService()
