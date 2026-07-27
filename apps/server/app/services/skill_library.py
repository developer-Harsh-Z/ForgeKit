import httpx
import json
from pathlib import Path
from typing import Optional

SKILLS_CACHE_DIR = Path(__file__).parent.parent.parent.parent / "data" / "skills"
REPO_BASE = "https://raw.githubusercontent.com/VoltAgent/awesome-agent-skills/main"

SKILL_INDEX = {
    "nextjs": {"path": "skills/nextjs", "name": "Next.js Development", "agent": "developer"},
    "react": {"path": "skills/react", "name": "React Development", "agent": "developer"},
    "tailwind": {"path": "skills/tailwind", "name": "Tailwind CSS", "agent": "developer"},
    "typescript": {"path": "skills/typescript", "name": "TypeScript", "agent": "developer"},
    "python": {"path": "skills/python", "name": "Python Development", "agent": "developer"},
    "fastapi": {"path": "skills/fastapi", "name": "FastAPI Development", "agent": "developer"},
    "testing": {"path": "skills/testing", "name": "Testing Strategies", "agent": "tester"},
    "security": {"path": "skills/security", "name": "Security Best Practices", "agent": "reviewer"},
    "architecture": {"path": "skills/architecture", "name": "System Architecture", "agent": "architect"},
    "docker": {"path": "skills/docker", "name": "Docker & Containers", "agent": "developer"},
    "git": {"path": "skills/git", "name": "Git Workflows", "agent": "developer"},
    "database": {"path": "skills/database", "name": "Database Design", "agent": "architect"},
    "api-design": {"path": "skills/api-design", "name": "API Design", "agent": "architect"},
    "deployment": {"path": "skills/deployment", "name": "Deployment & CI/CD", "agent": "developer"},
    "performance": {"path": "skills/performance", "name": "Performance Optimization", "agent": "reviewer"},
}


class SkillLibrary:
    def __init__(self):
        self._cache: dict[str, str] = {}
        self._loaded = False
        SKILLS_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    async def load_skill(self, skill_id: str) -> Optional[str]:
        if skill_id in self._cache:
            return self._cache[skill_id]

        meta = SKILL_INDEX.get(skill_id)
        if not meta:
            return None

        skill_content = await self._fetch_skill(meta["path"])
        if skill_content:
            self._cache[skill_id] = skill_content
            cache_file = SKILLS_CACHE_DIR / f"{skill_id}.md"
            cache_file.write_text(skill_content, encoding="utf-8")
        return skill_content

    async def load_all(self) -> dict[str, str]:
        if self._loaded:
            return self._cache

        for skill_id in SKILL_INDEX:
            await self.load_skill(skill_id)
        self._loaded = True
        return self._cache

    async def get_skills_for_agent(self, agent_id: str) -> list[dict]:
        results = []
        for skill_id, meta in SKILL_INDEX.items():
            if meta.get("agent") == agent_id:
                content = await self.load_skill(skill_id)
                if content:
                    results.append({
                        "id": skill_id,
                        "name": meta["name"],
                        "content": content[:2000],
                    })
        return results

    async def _fetch_skill(self, repo_path: str) -> Optional[str]:
        for filename in ["SKILL.md", "skill.md", "README.md"]:
            url = f"{REPO_BASE}/{repo_path}/{filename}"
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    r = await client.get(url)
                    if r.status_code == 200:
                        return r.text
            except Exception:
                continue

        cached = SKILLS_CACHE_DIR / f"{repo_path.split('/')[-1]}.md"
        if cached.exists():
            return cached.read_text(encoding="utf-8")
        return None

    def get_available_skills(self) -> list[dict]:
        return [
            {"id": sid, "name": meta["name"], "agent": meta["agent"]}
            for sid, meta in SKILL_INDEX.items()
        ]


skill_library = SkillLibrary()
