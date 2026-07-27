import subprocess
import os
import logging
from pathlib import Path

log = logging.getLogger("forgekit.github")

WORKSPACE = Path(__file__).resolve().parent.parent.parent.parent / "workspace"


class GitHubService:
    """Wraps git CLI commands via subprocess."""

    def __init__(self, workspace: str | Path = WORKSPACE):
        self.workspace = Path(workspace)
        self.workspace.mkdir(parents=True, exist_ok=True)
        self._timeout = 30

    def _run(self, cwd: str | Path, *args: str) -> dict:
        try:
            result = subprocess.run(
                ["git"] + list(args),
                cwd=str(cwd),
                capture_output=True,
                text=True,
                timeout=self._timeout,
                shell=False,
            )
            stdout = result.stdout.strip()
            stderr = result.stderr.strip()
            return {
                "success": result.returncode == 0,
                "stdout": stdout,
                "stderr": stderr,
                "exit_code": result.returncode,
            }
        except FileNotFoundError:
            return {"success": False, "stdout": "", "stderr": "git is not installed", "exit_code": -1}
        except subprocess.TimeoutExpired:
            return {"success": False, "stdout": "", "stderr": f"git command timed out after {self._timeout}s", "exit_code": -2}
        except Exception as e:
            return {"success": False, "stdout": "", "stderr": str(e), "exit_code": -3}

    def clone(self, url: str, target_dir: str) -> dict:
        target = self.workspace / target_dir
        if target.exists():
            return {"success": False, "stderr": f"Directory '{target_dir}' already exists", "exit_code": 1}
        return self._run(self.workspace, "clone", url, target_dir)

    def init(self, path: str) -> dict:
        repo_dir = self.workspace / path if path else self.workspace
        repo_dir.mkdir(parents=True, exist_ok=True)
        return self._run(repo_dir, "init")

    def commit(self, path: str, message: str, files: list[str] | None = None) -> dict:
        repo_dir = self.workspace / path if path else self.workspace
        if files:
            for f in files:
                result = self._run(repo_dir, "add", f)
                if not result["success"]:
                    return result
        else:
            result = self._run(repo_dir, "add", "-A")
            if not result["success"]:
                return result
        return self._run(repo_dir, "commit", "-m", message)

    def push(self, path: str, remote: str = "origin", branch: str = "main") -> dict:
        repo_dir = self.workspace / path if path else self.workspace
        return self._run(repo_dir, "push", remote, branch)

    def pull(self, path: str, remote: str = "origin") -> dict:
        repo_dir = self.workspace / path if path else self.workspace
        return self._run(repo_dir, "pull", remote)

    def status(self, path: str) -> dict:
        repo_dir = self.workspace / path if path else self.workspace
        result = self._run(repo_dir, "status", "--porcelain")
        if result["success"]:
            lines = result["stdout"].splitlines() if result["stdout"] else []
            result["files"] = [{"status": l[:2].strip(), "path": l[3:]} for l in lines]
        return result

    def log(self, path: str, limit: int = 10) -> dict:
        repo_dir = self.workspace / path if path else self.workspace
        result = self._run(repo_dir, "log", f"--max-count={limit}", "--pretty=format:%H|%an|%ae|%ai|%s")
        if result["success"]:
            commits = []
            for line in result["stdout"].splitlines():
                parts = line.split("|", 4)
                if len(parts) == 5:
                    commits.append({
                        "hash": parts[0],
                        "author": parts[1],
                        "email": parts[2],
                        "date": parts[3],
                        "message": parts[4],
                    })
            result["commits"] = commits
        return result

    def create_branch(self, path: str, name: str) -> dict:
        repo_dir = self.workspace / path if path else self.workspace
        return self._run(repo_dir, "branch", name)

    def diff(self, path: str) -> dict:
        repo_dir = self.workspace / path if path else self.workspace
        return self._run(repo_dir, "diff")


github = GitHubService()
