import asyncio
import os
import subprocess
from typing import AsyncGenerator
from pathlib import Path

WORKSPACE_ROOT = Path(os.environ.get("FORGEKIT_WORKSPACE", Path(__file__).parent.parent.parent.parent / "workspace"))


class TerminalSession:
    def __init__(self):
        self._cwd = str(WORKSPACE_ROOT)
        self._history: list[str] = []

    @property
    def is_running(self) -> bool:
        return True

    async def start(self) -> dict:
        return {"status": "started", "pid": os.getpid(), "cwd": self._cwd}

    async def stop(self) -> dict:
        return {"status": "stopped"}

    async def execute(self, command: str) -> AsyncGenerator[str, None]:
        self._history.append(command)

        if command.strip().lower() in ("exit", "quit"):
            yield "[info] Bye!\n"
            return

        if command.strip().startswith("cd "):
            new_dir = command.strip()[3:].strip().strip('"').strip("'")
            target = os.path.join(self._cwd, new_dir) if not os.path.isabs(new_dir) else new_dir
            if os.path.isdir(target):
                self._cwd = target
                yield f"[info] cd {self._cwd}\n"
            else:
                yield f"[error] Not found: {new_dir}\n"
            return

        if command.strip() in ("cls", "clear"):
            yield "\x1b[2J\x1b[H"
            return

        try:
            is_windows = os.name == "nt"
            result = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.STDOUT,
                cwd=self._cwd,
                env={**os.environ, "FORCE_COLOR": "0"},
            )
            stdout, _ = await asyncio.wait_for(result.communicate(), timeout=30)
            output = stdout.decode("utf-8", errors="replace")
            if output:
                yield output
            if result.returncode and result.returncode != 0:
                yield f"\n[exit code: {result.returncode}]\n"
        except asyncio.TimeoutError:
            yield "[error] Command timed out (30s)\n"
        except Exception as e:
            yield f"[error] {e}\n"


terminal = TerminalSession()
