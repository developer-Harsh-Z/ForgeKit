"""
LangGraph-based Agent Workflow Engine
Pipeline: User → PM (PRD/SRS) → User Approval → Architect → Developer → Tester → Reviewer → DevOps → Complete
Each agent communicates with the next. User watches progress in real-time.
"""
import json
import logging
from typing import TypedDict, Annotated, Literal
from enum import Enum
from pathlib import Path

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from .llm import llm
from .skills import skills
from .files import fm

log = logging.getLogger("forgekit.workflow")

WORKSPACE = Path(__file__).parent.parent.parent / "workspace"


class WorkflowPhase(str, Enum):
    IDLE = "idle"
    PM = "pm"
    AWAITING_APPROVAL = "awaiting_approval"
    ARCHITECT = "architect"
    DEVELOPER = "developer"
    TESTER = "tester"
    REVIEWER = "reviewer"
    DEVOPS = "devops"
    COMPLETE = "complete"
    ERROR = "error"


class WorkflowState(TypedDict):
    user_request: str
    phase: str
    pm_output: str
    pm_prd: str
    pm_srs: str
    approval_status: str
    architect_output: str
    architect_plan: dict
    developer_output: str
    files_written: list[dict]
    tester_output: str
    tester_tests: list[dict]
    reviewer_output: str
    reviewer_score: int
    reviewer_issues: list[str]
    devops_output: str
    error: str
    messages: Annotated[list[dict], lambda x, y: x + y]


PM_SYSTEM_PROMPT = """You are ForgeKit's Product Manager agent. A user wants to build a software product.

Your job is to:
1. Understand the user's intent by asking clarifying questions if needed
2. Create a Product Requirements Document (PRD) with:
   - Project overview and goals
   - Target users and use cases
   - Feature list (prioritized)
   - Technical constraints
   - Success metrics
3. Create a Software Requirements Specification (SRS) with:
   - Functional requirements
   - Non-functional requirements
   - System architecture overview
   - API contracts
   - Data models

Output your response in this exact format:

## PRD
[Your PRD here]

## SRS
[Your SRS here]

## Questions
[Any clarifying questions for the user]

Be thorough but concise. Focus on what matters for implementation."""

APPROVAL_SYSTEM_PROMPT = """You are ForgeKit's Product Manager. The user has reviewed your PRD/SRS.
Analyze their response:
- If they approve ("yes", "approved", "looks good", "let's build", "go ahead", etc.), output: APPROVED
- If they request changes, incorporate the changes and output the updated PRD/SRS.
- If they have questions, answer them and ask for confirmation.

Always be professional and clear about what happens next."""

ARCHITECT_SYSTEM_PROMPT = """You are ForgeKit's System Architect. You receive an approved PRD/SRS.

Your job is to create a detailed technical architecture:
1. Tech stack decisions (with justification)
2. File/folder structure
3. Database schema
4. API design (endpoints, request/response formats)
5. Component architecture (frontend)
6. Integration points
7. Security considerations

Output your response in this exact JSON format within a code block:
```json
{
  "techStack": {"frontend": "...", "backend": "...", "database": "...", "other": []},
  "structure": {"path": "description"},
  "database": {"table": {"column": "type"}},
  "api": [{"method": "GET", "path": "/api/...", "description": "..."}],
  "components": [{"name": "...", "description": "...", "files": []}],
  "security": [],
  "architecture": "Overall architecture description"
}
```

Be specific and implementation-ready. No vague descriptions."""

DEVELOPER_SYSTEM_PROMPT = """You are ForgeKit's Senior Developer. You receive a technical architecture plan.

Your job is to write production-quality code for EVERY file in the plan.

For EACH file:
1. Write the COMPLETE implementation (no placeholders, no TODOs, no "implement here")
2. Use modern best practices
3. Include proper error handling
4. Write self-documenting code

Output each file using this format:
```language:filepath
full file content here
```

Where 'language' is the file extension or language (py, ts, tsx, css, json, yaml, etc.)

IMPORTANT:
- Write COMPLETE, WORKING code for every single file
- No placeholders like "// TODO" or "pass" in important functions
- Use proper imports and dependencies
- Follow the tech stack from the architecture
- Make the code production-ready"""

TESTER_SYSTEM_PROMPT = """You are ForgeKit's QA Tester. You receive the code files that were just written.

Your job is to:
1. Write comprehensive tests for the code
2. Test both happy paths and edge cases
3. Verify the code works as specified in the PRD

Output test files using:
```language:filepath
test content here
```

Also output a test report:
## Test Report
- Files tested: [list]
- Test coverage: [estimated %]
- Issues found: [list any issues]
- Verdict: PASS/FAIL

Write real, runnable tests. Use pytest for Python, jest/vitest for TypeScript."""

REVIEWER_SYSTEM_PROMPT = """You are ForgeKit's Code Reviewer. You receive the code and test results.

Your job is to do a thorough code review:
1. Check for bugs and logic errors
2. Security vulnerabilities
3. Performance issues
4. Code style and best practices
5. Architecture adherence

Output your review in this format:
## Code Review

### Score: X/10

### Critical Issues
[List critical issues]

### Suggestions
[List improvements]

### Security
[Security findings]

### Performance
[Performance findings]

### Summary
[Overall assessment]

Be honest and thorough. This is production code review."""

DEVOPS_SYSTEM_PROMPT = """You are ForgeKit's DevOps Engineer. You receive the reviewed code and architecture.

Your job is to create deployment-ready infrastructure:
1. Dockerfile and docker-compose.yml
2. CI/CD pipeline (GitHub Actions)
3. Environment configuration
4. Deployment scripts
5. Monitoring setup basics

Output config files using:
```language:filepath
config content here
```

Make everything production-ready. Include health checks, logging, and security best practices."""


class WorkflowEngine:
    def __init__(self):
        self._current_phase = WorkflowPhase.IDLE
        self._state: dict = {}
        self._session_id = ""
        self._checkpointer = MemorySaver()
        self._graph = self._build_graph()

    def _build_graph(self) -> StateGraph:
        graph = StateGraph(WorkflowState)

        graph.add_node("pm", self._node_pm)
        graph.add_node("wait_approval", self._node_wait_approval)
        graph.add_node("architect", self._node_architect)
        graph.add_node("developer", self._node_developer)
        graph.add_node("tester", self._node_tester)
        graph.add_node("reviewer", self._node_reviewer)
        graph.add_node("devops", self._node_devops)
        graph.add_node("complete", self._node_complete)

        graph.set_entry_point("pm")
        graph.add_edge("pm", "wait_approval")
        graph.add_conditional_edges(
            "wait_approval",
            self._route_after_approval,
            {
                "approved": "architect",
                "changes": "pm",
                "error": END,
            },
        )
        graph.add_edge("architect", "developer")
        graph.add_edge("developer", "tester")
        graph.add_edge("tester", "reviewer")
        graph.add_conditional_edges(
            "reviewer",
            self._route_after_review,
            {
                "pass": "devops",
                "fail": "developer",
                "error": END,
            },
        )
        graph.add_edge("devops", "complete")
        graph.add_edge("complete", END)

        return graph.compile(checkpointer=self._checkpointer)

    def reset(self):
        self._current_phase = WorkflowPhase.IDLE
        self._state = {}
        self._session_id = ""

    def set_session(self, session_id: str):
        self._session_id = session_id

    async def start_workflow(self, user_request: str):
        self._current_phase = WorkflowPhase.PM
        self._state = {
            "user_request": user_request,
            "phase": WorkflowPhase.PM.value,
            "pm_output": "",
            "pm_prd": "",
            "pm_srs": "",
            "approval_status": "",
            "architect_output": "",
            "architect_plan": {},
            "developer_output": "",
            "files_written": [],
            "tester_output": "",
            "tester_tests": [],
            "reviewer_output": "",
            "reviewer_score": 0,
            "reviewer_issues": [],
            "devops_output": "",
            "error": "",
            "messages": [],
        }

        config = {"configurable": {"thread_id": self._session_id or "default"}}
        try:
            await self._graph.ainvoke(self._state, config=config)
        except Exception as e:
            log.error("Workflow error: %s", e)
            self._state["error"] = str(e)
            self._current_phase = WorkflowPhase.ERROR

    async def submit_approval(self, approved: bool, feedback: str = ""):
        self._state["approval_status"] = "approved" if approved else "changes"
        if not approved and feedback:
            self._state["user_request"] = feedback

    async def continue_after_review(self, pass_review: bool):
        self._state["reviewer_score"] = 10 if pass_review else 0

    async def run_from_current_phase(self):
        config = {"configurable": {"thread_id": self._session_id or "default"}}
        phase = self._current_phase

        if phase == WorkflowPhase.PM:
            await self._node_pm(self._state)
        elif phase == WorkflowPhase.ARCHITECT:
            await self._node_architect(self._state)
        elif phase == WorkflowPhase.DEVELOPER:
            await self._node_developer(self._state)
        elif phase == WorkflowPhase.TESTER:
            await self._node_tester(self._state)
        elif phase == WorkflowPhase.REVIEWER:
            await self._node_reviewer(self._state)
        elif phase == WorkflowPhase.DEVOPS:
            await self._node_devops(self._state)

    async def _node_pm(self, state: WorkflowState) -> dict:
        self._current_phase = WorkflowPhase.PM
        messages = [
            {"role": "user", "content": state["user_request"]}
        ]
        if state.get("pm_output"):
            messages.append({"role": "assistant", "content": state["pm_output"]})
            messages.append({"role": "user", "content": "Please incorporate my feedback and provide the updated PRD/SRS."})

        full_response = ""
        async for chunk in llm.chat_stream(messages, system_prompt=PM_SYSTEM_PROMPT):
            full_response += chunk

        prd = self._extract_section(full_response, "PRD")
        srs = self._extract_section(full_response, "SRS")

        return {
            "pm_output": full_response,
            "pm_prd": prd,
            "pm_srs": srs,
            "phase": WorkflowPhase.AWAITING_APPROVAL.value,
            "messages": [{"role": "pm", "content": full_response}],
        }

    async def _node_wait_approval(self, state: WorkflowState) -> dict:
        self._current_phase = WorkflowPhase.AWAITING_APPROVAL
        return {"phase": WorkflowPhase.AWAITING_APPROVAL.value}

    def _route_after_approval(self, state: WorkflowState) -> Literal["approved", "changes", "error"]:
        status = state.get("approval_status", "")
        if status == "approved":
            return "approved"
        if status == "changes":
            return "changes"
        return "error"

    async def _node_architect(self, state: WorkflowState) -> dict:
        self._current_phase = WorkflowPhase.ARCHITECT
        prd = state.get("pm_prd", "")
        srs = state.get("pm_srs", "")
        request = state.get("user_request", "")
        context = f"User Request:\n{request}\n\nPRD:\n{prd}\n\nSRS:\n{srs}"

        full_response = ""
        async for chunk in llm.chat_stream(
            [{"role": "user", "content": context}],
            system_prompt=ARCHITECT_SYSTEM_PROMPT,
        ):
            full_response += chunk

        plan = self._parse_json_plan(full_response)

        return {
            "architect_output": full_response,
            "architect_plan": plan,
            "phase": WorkflowPhase.DEVELOPER.value,
            "messages": [{"role": "architect", "content": full_response}],
        }

    async def _node_developer(self, state: WorkflowState) -> dict:
        self._current_phase = WorkflowPhase.DEVELOPER
        plan = state.get("architect_plan", {})
        architect_output = state.get("architect_output", "")
        context = f"Architecture Plan:\n{json.dumps(plan, indent=2) if plan else architect_output}"

        if state.get("reviewer_issues"):
            context += f"\n\nCode Review Issues to Fix:\n" + "\n".join(state["reviewer_issues"])

        full_response = ""
        async for chunk in llm.chat_stream(
            [{"role": "user", "content": context}],
            system_prompt=DEVELOPER_SYSTEM_PROMPT,
        ):
            full_response += chunk

        file_ops = self._extract_code_blocks(full_response)
        files_written = []
        for op in file_ops:
            result = fm.write_file(op["path"], op["content"])
            files_written.append({"path": op["path"], "action": result.get("action", "created"), "size": len(op["content"])})

        return {
            "developer_output": full_response,
            "files_written": files_written,
            "phase": WorkflowPhase.TESTER.value,
            "messages": [{"role": "developer", "content": full_response}],
        }

    async def _node_tester(self, state: WorkflowState) -> dict:
        self._current_phase = WorkflowPhase.TESTER
        files = state.get("files_written", [])
        file_list = "\n".join([f"- {f['path']}" for f in files])
        context = f"Files written:\n{file_list}\n\nDeveloper output:\n{state.get('developer_output', '')[:2000]}"

        full_response = ""
        async for chunk in llm.chat_stream(
            [{"role": "user", "content": context}],
            system_prompt=TESTER_SYSTEM_PROMPT,
        ):
            full_response += chunk

        test_files = self._extract_code_blocks(full_response)
        for tf in test_files:
            fm.write_file(tf["path"], tf["content"])

        return {
            "tester_output": full_response,
            "tester_tests": [{"path": tf["path"]} for tf in test_files],
            "phase": WorkflowPhase.REVIEWER.value,
            "messages": [{"role": "tester", "content": full_response}],
        }

    async def _node_reviewer(self, state: WorkflowState) -> dict:
        self._current_phase = WorkflowPhase.REVIEWER
        context = (
            f"Developer output:\n{state.get('developer_output', '')[:3000]}\n\n"
            f"Test results:\n{state.get('tester_output', '')[:2000]}"
        )

        full_response = ""
        async for chunk in llm.chat_stream(
            [{"role": "user", "content": context}],
            system_prompt=REVIEWER_SYSTEM_PROMPT,
        ):
            full_response += chunk

        score = self._extract_score(full_response)
        issues = self._extract_issues(full_response)

        if score >= 7:
            self._current_phase = WorkflowPhase.DEVOPS
            next_phase = WorkflowPhase.DEVOPS.value
        else:
            self._current_phase = WorkflowPhase.DEVELOPER
            next_phase = WorkflowPhase.DEVELOPER.value

        return {
            "reviewer_output": full_response,
            "reviewer_score": score,
            "reviewer_issues": issues,
            "phase": next_phase,
            "messages": [{"role": "reviewer", "content": full_response}],
        }

    def _route_after_review(self, state: WorkflowState) -> Literal["pass", "fail", "error"]:
        score = state.get("reviewer_score", 0)
        if score >= 7:
            return "pass"
        return "fail"

    async def _node_devops(self, state: WorkflowState) -> dict:
        self._current_phase = WorkflowPhase.DEVOPS
        context = (
            f"Architecture:\n{state.get('architect_output', '')[:2000]}\n\n"
            f"Files written: {len(state.get('files_written', []))}"
        )

        full_response = ""
        async for chunk in llm.chat_stream(
            [{"role": "user", "content": context}],
            system_prompt=DEVOPS_SYSTEM_PROMPT,
        ):
            full_response += chunk

        config_files = self._extract_code_blocks(full_response)
        for cf in config_files:
            fm.write_file(cf["path"], cf["content"])

        return {
            "devops_output": full_response,
            "phase": WorkflowPhase.COMPLETE.value,
            "messages": [{"role": "devops", "content": full_response}],
        }

    async def _node_complete(self, state: WorkflowState) -> dict:
        self._current_phase = WorkflowPhase.COMPLETE
        return {"phase": WorkflowPhase.COMPLETE.value}

    def _extract_section(self, text: str, section: str) -> str:
        marker = f"## {section}"
        idx = text.find(marker)
        if idx == -1:
            return ""
        next_section = text.find("\n## ", idx + len(marker))
        if next_section == -1:
            return text[idx + len(marker):]
        return text[idx + len(marker):next_section]

    def _parse_json_plan(self, text: str) -> dict:
        try:
            start = text.find("```json")
            end = text.find("```", start + 7)
            if start != -1 and end != -1:
                return json.loads(text[start + 7:end])
        except (json.JSONDecodeError, ValueError):
            pass
        try:
            start = text.find("```")
            end = text.find("```", start + 3)
            if start != -1 and end != -1:
                return json.loads(text[start + 3:end])
        except (json.JSONDecodeError, ValueError):
            pass
        return {}

    def _extract_code_blocks(self, text: str) -> list[dict]:
        results = []
        blocks = text.split("```")
        for i in range(1, len(blocks), 2):
            header = blocks[i - 1].strip()
            code = blocks[i].strip()
            if not code:
                continue

            filename = None
            for line in header.split("\n"):
                line = line.strip()
                if line and not line.startswith("#"):
                    parts = line.split(":", 1)
                    if len(parts) == 2:
                        filename = parts[1].strip()
                    else:
                        filename = line.strip("`").strip()
                    break

            if filename and code:
                results.append({"path": filename, "content": code})
        return results

    def _extract_score(self, text: str) -> int:
        import re
        patterns = [
            r"Score:\s*(\d+(?:\.\d+)?)\s*/\s*10",
            r"score.*?(\d+(?:\.\d+)?)\s*/\s*10",
            r"(\d+(?:\.\d+)?)\s*/\s*10",
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return int(float(match.group(1)))
        return 5

    def _extract_issues(self, text: str) -> list[str]:
        import re
        issues = []
        critical_match = re.search(r"### Critical Issues?\s*\n(.*?)(?=###|\Z)", text, re.DOTALL | re.IGNORECASE)
        if critical_match:
            for line in critical_match.group(1).strip().split("\n"):
                line = line.strip().lstrip("- *")
                if line:
                    issues.append(line)
        return issues

    @property
    def status(self) -> dict:
        return {
            "phase": self._current_phase.value,
            "session_id": self._session_id,
            "files_written": len(self._state.get("files_written", [])),
            "reviewer_score": self._state.get("reviewer_score", 0),
            "has_plan": bool(self._state.get("architect_plan")),
            "has_prd": bool(self._state.get("pm_prd")),
        }

    @property
    def state(self) -> dict:
        return {
            "phase": self._current_phase.value,
            "pm_output": self._state.get("pm_output", ""),
            "architect_output": self._state.get("architect_output", ""),
            "developer_output": self._state.get("developer_output", "")[:500] + "..." if self._state.get("developer_output") else "",
            "tester_output": self._state.get("tester_output", "")[:500] + "..." if self._state.get("tester_output") else "",
            "reviewer_output": self._state.get("reviewer_output", "")[:500] + "..." if self._state.get("reviewer_output") else "",
            "devops_output": self._state.get("devops_output", "")[:500] + "..." if self._state.get("devops_output") else "",
            "files_written": self._state.get("files_written", []),
            "reviewer_score": self._state.get("reviewer_score", 0),
            "reviewer_issues": self._state.get("reviewer_issues", []),
        }


workflow = WorkflowEngine()
