import logging
import os
import subprocess
import shutil
import tempfile
import time
import uuid
from pathlib import Path

log = logging.getLogger("forgekit.sandbox")

LANGUAGE_MAP = {
    "python": {"ext": ".py", "image": "python:3.12-slim", "cmd": ["python", "/code/run.py"]},
    "javascript": {"ext": ".js", "image": "node:20-slim", "cmd": ["node", "/code/run.js"]},
    "typescript": {"ext": ".ts", "image": "node:20-slim", "cmd": ["npx", "tsx", "/code/run.ts"]},
    "html": {"ext": ".html", "image": "python:3.12-slim", "cmd": None},
    "shell": {"ext": ".sh", "image": "python:3.12-slim", "cmd": ["sh", "/code/run.sh"]},
}


def _docker_available() -> bool:
    try:
        result = subprocess.run(
            ["docker", "info"],
            capture_output=True,
            timeout=5,
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False


class DockerSandbox:
    def __init__(self):
        self._active: dict[str, dict] = {}
        self._docker_ok: bool | None = None

    def _check_docker(self) -> bool:
        if self._docker_ok is None:
            self._docker_ok = _docker_available()
            if not self._docker_ok:
                log.warning("Docker not available - sandbox operations will fail")
        return self._docker_ok

    def _run_docker(self, args: list[str], timeout: int = 60) -> subprocess.CompletedProcess:
        cmd = ["docker"] + args
        log.debug("Running: %s", " ".join(cmd))
        try:
            return subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
        except FileNotFoundError:
            raise RuntimeError("Docker is not installed or not in PATH")
        except subprocess.TimeoutExpired:
            raise RuntimeError(f"Docker command timed out after {timeout}s")

    async def run_code(self, code: str, language: str = "python", timeout: int = 30) -> dict:
        if not self._check_docker():
            return {"error": "Docker is not available", "exit_code": -1}

        lang = LANGUAGE_MAP.get(language.lower())
        if not lang:
            return {"error": f"Unsupported language: {language}", "exit_code": -1}

        if not code.strip():
            return {"error": "No code provided", "exit_code": -1}

        container_name = f"sandbox-run-{uuid.uuid4().hex[:12]}"
        tmpdir = tempfile.mkdtemp(prefix="forgekit-sandbox-")

        try:
            code_file = Path(tmpdir) / f"run{lang['ext']}"
            code_file.write_text(code, encoding="utf-8")

            cmd = lang["cmd"]
            if cmd is None:
                return {"error": "Use /api/sandbox/serve for HTML files", "exit_code": -1}

            docker_args = [
                "run",
                "--rm",
                "--name", container_name,
                "--memory=256m",
                "--cpus=1",
                "--network=none",
                "--read-only",
                "-v", f"{tmpdir}:/code:ro",
                "-w", "/code",
                lang["image"],
            ] + cmd

            try:
                result = self._run_docker(docker_args, timeout=timeout + 5)
                timed_out = False
            except RuntimeError as e:
                if "timed out" in str(e).lower():
                    self._kill_container(container_name)
                    timed_out = True
                    result = None
                else:
                    raise

            if timed_out:
                return {
                    "output": "",
                    "error": f"Execution timed out after {timeout}s",
                    "exit_code": -1,
                    "container_name": container_name,
                    "timed_out": True,
                }

            stdout = result.stdout if result.stdout else ""
            stderr = result.stderr if result.stderr else ""

            return {
                "output": stdout,
                "error": stderr,
                "exit_code": result.returncode,
                "container_name": container_name,
                "timed_out": False,
            }

        except Exception as e:
            log.error("Sandbox run error: %s", e)
            self._kill_container(container_name)
            return {"error": str(e), "exit_code": -1}
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

    async def serve_html(self, html: str, port: int = 8080) -> dict:
        if not self._check_docker():
            return {"error": "Docker is not available"}

        if not html.strip():
            return {"error": "No HTML content provided"}

        container_name = f"sandbox-serve-{uuid.uuid4().hex[:12]}"
        tmpdir = tempfile.mkdtemp(prefix="forgekit-serve-")

        try:
            html_file = Path(tmpdir) / "index.html"
            html_file.write_text(html, encoding="utf-8")

            docker_args = [
                "run",
                "-d",
                "--name", container_name,
                "--memory=128m",
                "--cpus=0.5",
                "-p", f"{port}:{port}",
                "-v", f"{tmpdir}:/usr/share/nginx/html:ro",
                "python:3.12-slim",
                "python", "-m", "http.server", str(port), "--directory", "/usr/share/nginx/html",
            ]

            result = self._run_docker(docker_args, timeout=15)

            if result.returncode != 0:
                return {"error": result.stderr or "Failed to start container"}

            container_id = (result.stdout or "").strip()

            info = {
                "container_id": container_id,
                "container_name": container_name,
                "port": port,
                "preview_url": f"http://localhost:{port}",
                "started_at": time.time(),
            }
            self._active[container_name] = info
            return info

        except Exception as e:
            log.error("Sandbox serve error: %s", e)
            self._kill_container(container_name)
            shutil.rmtree(tmpdir, ignore_errors=True)
            return {"error": str(e)}

    async def stop_sandbox(self, container_id: str) -> dict:
        container_name = None
        for name, info in self._active.items():
            if info["container_id"] == container_id or name == container_id:
                container_name = name
                break

        target = container_name or container_id
        stopped = self._kill_container(target)

        if container_name and container_name in self._active:
            del self._active[container_name]

        return {"stopped": stopped, "container": target}

    async def list_sandboxes(self) -> list[dict]:
        self._sync_containers()
        return list(self._active.values())

    def _kill_container(self, name: str) -> bool:
        try:
            self._run_docker(["stop", "-t", "2", name], timeout=10)
            self._run_docker(["rm", "-f", name], timeout=10)
            return True
        except Exception:
            return False

    def _sync_containers(self):
        try:
            result = self._run_docker(
                ["ps", "-a", "--filter", "name=sandbox-", "--format", "{{.Names}}"],
                timeout=10,
            )
            if result.returncode == 0:
                running = set((result.stdout or "").strip().splitlines())
                dead = [n for n in self._active if n not in running]
                for n in dead:
                    del self._active[n]
        except Exception:
            pass


sandbox = DockerSandbox()
