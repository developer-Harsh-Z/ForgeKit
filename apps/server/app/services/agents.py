"""
Agent Orchestrator — bridges the LangGraph workflow engine with the WebSocket API.
Handles: workflow commands, direct chat (non-workflow), memory integration.
"""
import json
from typing import AsyncGenerator
from .llm import llm
from .skills import skills
from .files import fm
from .workflow import workflow, WorkflowPhase
from ..memory.session import session_manager
from ..memory.vector_store import vector_store
from ..memory.knowledge_graph import knowledge_graph


class AgentOrchestrator:
    def __init__(self):
        self._session_id: str = ""

    def reset(self):
        workflow.reset()

    def set_session(self, session_id: str):
        self._session_id = session_id
        workflow.set_session(session_id)

    async def route_message(self, user_message: str, agent_override: str = "") -> AsyncGenerator[dict, None]:
        if self._session_id:
            try:
                await session_manager.add_message(self._session_id, "user", user_message)
            except Exception:
                pass

        current_phase = workflow._current_phase

        if current_phase == WorkflowPhase.AWAITING_APPROVAL:
            async for event in self._handle_approval(user_message):
                yield event
            return

        if current_phase in (WorkflowPhase.DEVELOPER, WorkflowPhase.TESTER, WorkflowPhase.REVIEWER, WorkflowPhase.DEVOPS):
            async for event in self._handle_workflow_continue(user_message):
                yield event
            return

        if agent_override and agent_override != "auto":
            async for event in self._handle_direct_agent(user_message, agent_override):
                yield event
            return

        if self._should_start_workflow(user_message):
            async for event in self._start_new_workflow(user_message):
                yield event
            return

        async for event in self._handle_direct_chat(user_message):
            yield event

    def _should_start_workflow(self, message: str) -> bool:
        workflow_signals = [
            "build", "create", "make", "develop", "design", "implement",
            "app", "website", "project", "product", "saas", "platform",
            "landing page", "dashboard", "ecommerce", "blog", "portfolio",
            "api", "fullstack", "full stack", "frontend", "backend",
            "mobile app", "web app", "startup", "mvp",
        ]
        lower = message.lower()
        return any(signal in lower for signal in workflow_signals) or len(message.split()) > 8

    async def _start_new_workflow(self, user_message: str) -> AsyncGenerator[dict, None]:
        yield {"type": "thinking", "agent": "pm", "content": "Starting product workflow..."}
        yield {"type": "workflow_start", "content": "Product Manager is analyzing your request..."}

        workflow.set_session(self._session_id)
        workflow._state = {
            "user_request": user_message,
            "phase": WorkflowPhase.PM.value,
            "pm_output": "", "pm_prd": "", "pm_srs": "",
            "approval_status": "", "architect_output": "", "architect_plan": {},
            "developer_output": "", "files_written": [],
            "tester_output": "", "tester_tests": [],
            "reviewer_output": "", "reviewer_score": 0, "reviewer_issues": [],
            "devops_output": "", "error": "", "messages": [],
        }
        workflow._current_phase = WorkflowPhase.PM

        messages = [{"role": "user", "content": user_message}]
        full_response = ""
        try:
            async for chunk in llm.chat_stream(messages, system_prompt=self._get_pm_prompt()):
                full_response += chunk
                yield {"type": "token", "agent": "pm", "content": chunk}
        except Exception as e:
            yield {"type": "error", "content": f"PM agent error: {e}"}
            return

        workflow._state["pm_output"] = full_response
        workflow._state["pm_prd"] = workflow._extract_section(full_response, "PRD")
        workflow._state["pm_srs"] = workflow._extract_section(full_response, "SRS")
        workflow._current_phase = WorkflowPhase.AWAITING_APPROVAL

        yield {"type": "agent_end", "agent": "pm", "content": full_response}
        yield {"type": "workflow_awaiting_approval", "content": "PRD/SRS ready. Please review and approve to continue."}

        if self._session_id:
            try:
                await session_manager.add_message(self._session_id, "assistant", full_response, agent="pm")
                knowledge_graph.add_decision("Started workflow", user_message, "pm", "initiation")
            except Exception:
                pass

    async def _handle_approval(self, user_message: str) -> AsyncGenerator[dict, None]:
        lower = user_message.lower().strip()
        approve_signals = ["yes", "approved", "approve", "looks good", "let's build", "go ahead", "proceed", "ship it", "do it", "ok", "okay", "good", "perfect", "great", "sounds good"]
        is_approved = any(signal in lower for signal in approve_signals)

        workflow._state["approval_status"] = "approved" if is_approved else "changes"
        if not is_approved:
            workflow._state["user_request"] = user_message

        if is_approved:
            yield {"type": "workflow_approved", "content": "PRD approved! Starting architecture design..."}
            async for event in self._run_phase(WorkflowPhase.ARCHITECT, self._get_architect_prompt()):
                yield event

            async for event in self._run_phase(WorkflowPhase.DEVELOPER, self._get_developer_prompt()):
                yield event

            async for event in self._run_phase(WorkflowPhase.TESTER, self._get_tester_prompt()):
                yield event

            review_result = await self._run_review()
            for event in review_result:
                yield event

            score = workflow._state.get("reviewer_score", 0)
            if score < 7:
                yield {"type": "workflow_feedback", "content": f"Review score: {score}/10. Developer will fix issues..."}
                workflow._state["reviewer_issues"] = workflow._state.get("reviewer_issues", [])
                async for event in self._run_phase(WorkflowPhase.DEVELOPER, self._get_developer_fix_prompt()):
                    yield event

            async for event in self._run_phase(WorkflowPhase.DEVOPS, self._get_devops_prompt()):
                yield event

            yield {"type": "workflow_complete", "content": "All phases complete! Your project is built."}
            workflow._current_phase = WorkflowPhase.COMPLETE
        else:
            yield {"type": "workflow_changes", "content": "Incorporating your feedback..."}
            workflow._current_phase = WorkflowPhase.PM
            async for event in self._run_phase(WorkflowPhase.PM, self._get_pm_prompt()):
                yield event

    async def _handle_workflow_continue(self, user_message: str) -> AsyncGenerator[dict, None]:
        yield {"type": "thinking", "agent": "orchestrator", "content": "Continuing workflow..."}

    async def _run_phase(self, phase: WorkflowPhase, system_prompt: str) -> AsyncGenerator[dict, None]:
        workflow._current_phase = phase
        agent_id = phase.value

        yield {"type": "agent_start", "agent": agent_id, "name": skills.get_by_id(agent_id)["name"] if skills.get_by_id(agent_id) else agent_id, "color": skills.get_by_id(agent_id)["color"] if skills.get_by_id(agent_id) else "#3b82f6"}
        yield {"type": "thinking", "agent": agent_id, "content": f"Running {agent_id}..."}

        context = self._build_phase_context()
        messages = [{"role": "user", "content": context}]
        full_response = ""

        try:
            async for chunk in llm.chat_stream(messages, system_prompt=system_prompt):
                full_response += chunk
                yield {"type": "token", "agent": agent_id, "content": chunk}
        except Exception as e:
            yield {"type": "error", "agent": agent_id, "content": f"{agent_id} error: {e}"}
            return

        workflow._state[f"{agent_id}_output"] = full_response

        if phase == WorkflowPhase.ARCHITECT:
            workflow._state["architect_plan"] = workflow._parse_json_plan(full_response)
        elif phase == WorkflowPhase.DEVELOPER:
            code_blocks = workflow._extract_code_blocks(full_response)
            files_written = []
            for cb in code_blocks:
                result = fm.write_file(cb["path"], cb["content"])
                files_written.append(result)
                yield {"type": "file_update", "path": cb["path"], "content": cb["content"]}
            workflow._state["files_written"] = files_written
            if files_written:
                yield {"type": "files_written", "agent": agent_id, "results": files_written}
        elif phase == WorkflowPhase.TESTER:
            test_blocks = workflow._extract_code_blocks(full_response)
            for tb in test_blocks:
                fm.write_file(tb["path"], tb["content"])
                yield {"type": "file_update", "path": tb["path"], "content": tb["content"]}
            workflow._state["tester_tests"] = [{"path": tb["path"]} for tb in test_blocks]
        elif phase == WorkflowPhase.DEVOPS:
            config_blocks = workflow._extract_code_blocks(full_response)
            for cb in config_blocks:
                fm.write_file(cb["path"], cb["content"])
                yield {"type": "file_update", "path": cb["path"], "content": cb["content"]}

        workflow._state["messages"] = workflow._state.get("messages", []) + [{"role": agent_id, "content": full_response}]
        yield {"type": "agent_end", "agent": agent_id, "content": full_response}

        if self._session_id:
            try:
                await session_manager.add_message(self._session_id, "assistant", full_response, agent=agent_id)
            except Exception:
                pass

    async def _run_review(self) -> list[dict]:
        events = []
        workflow._current_phase = WorkflowPhase.REVIEWER
        agent_id = "reviewer"
        yield_dict = {"type": "agent_start", "agent": agent_id, "name": "Code Reviewer", "color": "#ef4444"}
        events.append(yield_dict)
        events.append({"type": "thinking", "agent": agent_id, "content": "Running code review..."})

        context = self._build_phase_context()
        messages = [{"role": "user", "content": context}]
        full_response = ""

        try:
            async for chunk in llm.chat_stream(messages, system_prompt=self._get_reviewer_prompt()):
                full_response += chunk
        except Exception as e:
            events.append({"type": "error", "agent": agent_id, "content": f"Review error: {e}"})
            return events

        score = workflow._extract_score(full_response)
        issues = workflow._extract_issues(full_response)
        workflow._state["reviewer_output"] = full_response
        workflow._state["reviewer_score"] = score
        workflow._state["reviewer_issues"] = issues
        workflow._state["messages"] = workflow._state.get("messages", []) + [{"role": agent_id, "content": full_response}]

        events.append({"type": "agent_end", "agent": agent_id, "content": full_response})
        events.append({"type": "review_complete", "score": score, "issues": issues})
        return events

    async def _handle_direct_agent(self, message: str, agent_id: str) -> AsyncGenerator[dict, None]:
        agent = skills.get_by_id(agent_id)
        if not agent:
            yield {"type": "error", "content": f"Unknown agent: {agent_id}"}
            return

        yield {"type": "agent_start", "agent": agent_id, "name": agent["name"], "color": agent["color"]}
        yield {"type": "thinking", "agent": agent_id, "content": f"Running {agent['name']}..."}

        memory_context = ""
        if self._session_id:
            try:
                memory_context = await session_manager.get_context(self._session_id, message)
            except Exception:
                pass

        system_prompt = agent["system_prompt"]
        if memory_context:
            system_prompt += f"\n\nRelevant memory:\n{memory_context}"

        kg_context = knowledge_graph.get_context(message)
        if kg_context:
            system_prompt += f"\n\nProject knowledge:\n{kg_context}"

        full_response = ""
        try:
            async for chunk in llm.chat_stream([{"role": "user", "content": message}], system_prompt=system_prompt):
                full_response += chunk
                yield {"type": "token", "agent": agent_id, "content": chunk}
        except Exception as e:
            yield {"type": "error", "agent": agent_id, "content": str(e)}
            return

        if agent_id == "developer":
            code_blocks = workflow._extract_code_blocks(full_response)
            for cb in code_blocks:
                fm.write_file(cb["path"], cb["content"])
                yield {"type": "file_update", "path": cb["path"], "content": cb["content"]}

        yield {"type": "agent_end", "agent": agent_id, "content": full_response}

        if self._session_id:
            try:
                await session_manager.add_message(self._session_id, "assistant", full_response, agent=agent_id)
            except Exception:
                pass

    async def _handle_direct_chat(self, message: str) -> AsyncGenerator[dict, None]:
        agent_id = self._detect_agent(message)
        agent = skills.get_by_id(agent_id)

        yield {"type": "agent_start", "agent": agent_id, "name": agent["name"], "color": agent["color"]}
        yield {"type": "thinking", "agent": agent_id, "content": f"Running {agent['name']}..."}

        memory_context = ""
        if self._session_id:
            try:
                memory_context = await session_manager.get_context(self._session_id, message)
            except Exception:
                pass

        system_prompt = agent["system_prompt"]
        if memory_context:
            system_prompt += f"\n\nRelevant memory:\n{memory_context}"

        full_response = ""
        try:
            async for chunk in llm.chat_stream([{"role": "user", "content": message}], system_prompt=system_prompt):
                full_response += chunk
                yield {"type": "token", "agent": agent_id, "content": chunk}
        except Exception as e:
            yield {"type": "error", "agent": agent_id, "content": str(e)}
            return

        yield {"type": "agent_end", "agent": agent_id, "content": full_response}

        if self._session_id:
            try:
                await session_manager.add_message(self._session_id, "assistant", full_response, agent=agent_id)
            except Exception:
                pass

    def _build_phase_context(self) -> str:
        state = workflow._state
        parts = []
        parts.append(f"Original request: {state.get('user_request', '')}")
        if state.get("pm_prd"):
            parts.append(f"\nPRD:\n{state['pm_prd']}")
        if state.get("pm_srs"):
            parts.append(f"\nSRS:\n{state['pm_srs']}")
        if state.get("architect_output"):
            parts.append(f"\nArchitecture:\n{state['architect_output'][:2000]}")
        if state.get("developer_output"):
            parts.append(f"\nDeveloper output:\n{state['developer_output'][:1000]}")
        if state.get("tester_output"):
            parts.append(f"\nTest results:\n{state['tester_output'][:1000]}")
        if state.get("reviewer_issues"):
            parts.append(f"\nIssues to fix:\n" + "\n".join(state["reviewer_issues"]))
        if state.get("files_written"):
            file_list = [f.get("path", "?") for f in state["files_written"]]
            parts.append(f"\nFiles written: {', '.join(file_list)}")
        return "\n".join(parts)

    def _get_pm_prompt(self) -> str:
        return skills.get_system_prompt("architect").replace("System Architect", "Product Manager") + """
You are ForgeKit's Product Manager. Analyze the user's request and create:
1. A Product Requirements Document (PRD) with goals, features, user stories, success metrics
2. A Software Requirements Specification (SRS) with functional/non-functional requirements, data models, API contracts

Format:
## PRD
[PRD content]

## SRS
[SRS content]

Be thorough but implementation-focused."""

    def _get_architect_prompt(self) -> str:
        return skills.get_system_prompt("architect")

    def _get_developer_prompt(self) -> str:
        return skills.get_system_prompt("developer")

    def _get_developer_fix_prompt(self) -> str:
        return skills.get_system_prompt("developer") + "\n\nIMPORTANT: You are fixing issues found during code review. Address all listed issues. Output the COMPLETE fixed files."

    def _get_tester_prompt(self) -> str:
        return skills.get_system_prompt("tester")

    def _get_reviewer_prompt(self) -> str:
        return skills.get_system_prompt("reviewer")

    def _get_devops_prompt(self) -> str:
        return skills.get_system_prompt("devops")

    def _detect_agent(self, message: str) -> str:
        lower = message.lower()
        devops_signals = ["docker", "deploy", "ci/cd", "kubernetes", "pipeline", "container"]
        if any(w in lower for w in devops_signals):
            return "devops"
        reviewer_signals = ["review", "audit", "security", "refactor", "debug"]
        if any(w in lower for w in reviewer_signals):
            return "reviewer"
        tester_signals = ["test", "spec", "coverage", "qa"]
        if any(w in lower for w in tester_signals):
            return "tester"
        docs_signals = ["documentation", "readme", "docs"]
        if any(w in lower for w in docs_signals):
            return "docs"
        return "developer"


orchestrator = AgentOrchestrator()
