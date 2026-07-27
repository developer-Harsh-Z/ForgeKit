"""
Agent Orchestrator — bridges the LangGraph workflow engine with the WebSocket API.
Uses graph.ainvoke() for state machine execution, streaming progress events.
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

        # If workflow is awaiting approval, handle the approval
        if current_phase == WorkflowPhase.AWAITING_APPROVAL:
            async for event in self._handle_approval(user_message):
                yield event
            return

        # If a direct agent is specified, use it
        if agent_override and agent_override != "auto":
            async for event in self._handle_direct_agent(user_message, agent_override):
                yield event
            return

        # Detect if this should start a full workflow
        if self._should_start_workflow(user_message):
            async for event in self._start_workflow_via_graph(user_message):
                yield event
            return

        # Default: direct chat with auto-detected agent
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

    async def _start_workflow_via_graph(self, user_message: str) -> AsyncGenerator[dict, None]:
        """Use LangGraph graph.ainvoke() to run the PM node."""
        yield {"type": "thinking", "agent": "pm", "content": "Starting product workflow..."}
        yield {"type": "workflow_start", "content": "Product Manager is analyzing your request..."}

        workflow.set_session(self._session_id)

        # Use LangGraph graph.ainvoke() — this runs through PM → wait_approval
        config = {"configurable": {"thread_id": self._session_id or "default"}}
        initial_state = {
            "user_request": user_message,
            "phase": WorkflowPhase.PM.value,
            "pm_output": "", "pm_prd": "", "pm_srs": "",
            "approval_status": "", "architect_output": "", "architect_plan": {},
            "developer_output": "", "files_written": [],
            "tester_output": "", "tester_tests": [],
            "reviewer_output": "", "reviewer_score": 0, "reviewer_issues": [],
            "devops_output": "", "error": "", "messages": [],
        }
        workflow._state = dict(initial_state)
        workflow._current_phase = WorkflowPhase.PM

        try:
            # graph.ainvoke runs PM node → wait_approval node → stops
            result = await workflow._graph.ainvoke(initial_state, config=config)
            workflow._state = dict(result)
            workflow._current_phase = WorkflowPhase(result.get("phase", WorkflowPhase.AWAITING_APPROVAL.value))

            pm_output = result.get("pm_output", "")
            yield {"type": "agent_end", "agent": "pm", "content": pm_output}
            yield {"type": "workflow_awaiting_approval", "content": "PRD/SRS ready. Please review and approve to continue."}

            if self._session_id:
                try:
                    await session_manager.add_message(self._session_id, "assistant", pm_output, agent="pm")
                except Exception:
                    pass
        except Exception as e:
            yield {"type": "error", "content": f"Workflow error: {e}"}

    async def _handle_approval(self, user_message: str) -> AsyncGenerator[dict, None]:
        lower = user_message.lower().strip()
        approve_signals = [
            "yes", "approved", "approve", "looks good", "let's build",
            "go ahead", "proceed", "ship it", "do it", "ok", "okay",
            "good", "perfect", "great", "sounds good", "build it",
        ]
        is_approved = any(signal in lower for signal in approve_signals)

        if is_approved:
            yield {"type": "workflow_approved", "content": "PRD approved! Running full pipeline via LangGraph..."}
        else:
            yield {"type": "workflow_changes", "content": "Incorporating your feedback..."}

        # Use LangGraph graph.ainvoke() to run the rest of the pipeline
        config = {"configurable": {"thread_id": self._session_id or "default"}}
        workflow._state["approval_status"] = "approved" if is_approved else "changes"
        if not is_approved:
            workflow._state["user_request"] = user_message

        try:
            result = await workflow._graph.ainvoke(workflow._state, config=config)
            workflow._state = dict(result)
            workflow._current_phase = WorkflowPhase(result.get("phase", WorkflowPhase.COMPLETE.value))

            # Stream intermediate outputs from the state
            for agent_id in ["architect", "developer", "tester", "reviewer", "devops"]:
                output = result.get(f"{agent_id}_output", "")
                if output:
                    agent_info = skills.get_by_id(agent_id)
                    yield {
                        "type": "agent_end",
                        "agent": agent_id,
                        "name": agent_info["name"] if agent_info else agent_id,
                        "color": agent_info["color"] if agent_info else "#3b82f6",
                        "content": output,
                    }

            files_written = result.get("files_written", [])
            if files_written:
                yield {"type": "files_written", "agent": "developer", "results": files_written}
                for fw in files_written:
                    path = fw.get("path", "")
                    content = fm.read_file(path)
                    if content:
                        yield {"type": "file_update", "path": path, "content": content}

            score = result.get("reviewer_score", 0)
            yield {"type": "review_complete", "score": score, "issues": result.get("reviewer_issues", [])}

            yield {"type": "workflow_complete", "content": f"Pipeline complete! Score: {score}/10. All files written."}

        except Exception as e:
            yield {"type": "error", "content": f"Pipeline error: {e}"}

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
