import json
import logging
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager
from pathlib import Path
from .services.llm import llm
from .services.agents import orchestrator
from .services.skills import skills
from .services.files import fm
from .services.terminal import terminal
from .services.skill_library import skill_library
from .services.github_service import github
from .services.sandbox import sandbox
from .services.browser import browser
from .services.workflow import workflow
from .memory.vector_store import vector_store
from .memory.session import session_manager
from .memory.knowledge_graph import knowledge_graph
from .services.collaboration import collab
from . import database as db
from .security import (
    SecurityHeadersMiddleware,
    RequestLoggingMiddleware,
    RateLimitMiddleware,
    CSRFMiddleware,
    sanitize_input,
    validate_path,
    validate_json,
    generate_csrf_token,
)

log = logging.getLogger("forgekit")


@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        db_ok = await db.init_db()
        log.info("Database: %s", "connected" if db_ok else "unavailable (using fallback)")
    except Exception as e:
        log.warning("Database init failed: %s", e)
    await llm.check_providers()
    llm_status = llm.status
    log.info("LLM providers: %s", json.dumps({k: v.get("available", False) for k, v in llm_status.items() if isinstance(v, dict)}))
    log.info("Active provider: %s", llm_status.get("active_provider", "none"))
    log.info("Workspace: %s", fm.root)
    try:
        await vector_store.initialize()
        vs = vector_store.get_stats()
        log.info("Vector store: conversations=%s knowledge=%s", vs.get("conversations", 0), vs.get("knowledge", 0))
    except Exception as e:
        log.warning("Vector store init failed: %s", e)
    log.info("Knowledge graph: %s nodes, %s edges",
             knowledge_graph.graph.number_of_nodes(), knowledge_graph.graph.number_of_edges())
    yield
    await terminal.stop()
    await llm.close()


app = FastAPI(
    title="ForgeKit API",
    description="Multi-Agent AI Development Platform — Production Grade",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RequestLoggingMiddleware)
app.add_middleware(RateLimitMiddleware)
app.add_middleware(CSRFMiddleware)


# ---------------------------------------------------------------------------
# Health / Config
# ---------------------------------------------------------------------------

@app.get("/api/health")
async def health_check():
    memory_stats = {}
    try:
        memory_stats = vector_store.get_stats()
    except Exception:
        memory_stats = {"conversations": 0, "knowledge": 0}
    return {
        "status": "ok",
        "service": "forgekit",
        "version": "2.0.0",
        "llm": llm.status,
        "memory": memory_stats,
        "knowledge_graph": knowledge_graph.get_stats(),
        "workspace": str(fm.root),
        "workflow": workflow.status,
    }


@app.get("/api/csrf-token")
async def get_csrf_token():
    token = generate_csrf_token()
    return {"csrf_token": token}


@app.get("/api/config")
async def get_config():
    return {
        "llm_providers": llm.status,
        "agents": [
            {"id": a["id"], "name": a["name"], "description": a["description"], "color": a["color"]}
            for a in skills.get_all()
        ],
        "workspace": str(fm.root),
        "memory": vector_store.get_stats(),
        "knowledge_graph": knowledge_graph.get_stats(),
        "workflow": workflow.status,
    }


# ---------------------------------------------------------------------------
# BYOK API Key Management
# ---------------------------------------------------------------------------

@app.get("/api/keys")
async def list_keys():
    return {"keys": llm.get_keys()}


@app.post("/api/keys")
async def set_api_key(body: dict):
    provider = body.get("provider", "")
    api_key = body.get("api_key", "")
    if not provider or not api_key:
        return {"success": False, "error": "provider and api_key required"}
    llm.set_key(provider, api_key)
    await llm.check_providers()
    return {"success": True, "status": llm.status}


@app.delete("/api/keys/{provider}")
async def remove_api_key(provider: str):
    llm.remove_key(provider)
    await llm.check_providers()
    return {"success": True, "status": llm.status}


@app.post("/api/keys/test")
async def test_api_key(body: dict):
    provider = body.get("provider", "")
    api_key = body.get("api_key", "")
    if not provider or not api_key:
        return {"success": False, "error": "provider and api_key required"}
    llm.set_key(provider, api_key)
    try:
        response = await llm.chat([{"role": "user", "content": "Say 'ok' only."}], provider_override=provider)
        return {"success": True, "response": response[:100]}
    except Exception as e:
        return {"success": False, "error": str(e)}


# ---------------------------------------------------------------------------
# Workflow Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/workflow")
async def get_workflow_status():
    return workflow.status


@app.get("/api/workflow/state")
async def get_workflow_state():
    return workflow.state


@app.post("/api/workflow/approve")
async def workflow_approve(body: dict):
    approved = body.get("approved", True)
    feedback = body.get("feedback", "")
    await workflow.submit_approval(approved, feedback)
    return {"success": True, "phase": workflow._current_phase.value}


@app.post("/api/workflow/reset")
async def workflow_reset():
    workflow.reset()
    return {"success": True}


@app.post("/api/workflow/continue")
async def workflow_continue(body: dict):
    pass_review = body.get("pass", True)
    await workflow.continue_after_review(pass_review)
    return {"success": True}


# ---------------------------------------------------------------------------
# Knowledge Graph Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/knowledge")
async def get_knowledge_graph():
    return knowledge_graph.get_stats()


@app.get("/api/knowledge/search")
async def search_knowledge(q: str, limit: int = 10):
    context = knowledge_graph.get_context(q, limit)
    return {"query": q, "context": context, "stats": knowledge_graph.get_stats()}


@app.get("/api/knowledge/entity/{entity}")
async def get_entity(entity: str):
    relationships = knowledge_graph.get_entity_relationships(entity)
    return {"entity": entity, "relationships": relationships}


@app.post("/api/knowledge/entity")
async def add_entity(body: dict):
    name = body.get("name", "")
    entity_type = body.get("type", "")
    properties = body.get("properties", {})
    if not name or not entity_type:
        return {"success": False, "error": "name and type required"}
    knowledge_graph.add_entity(name, entity_type, properties)
    return {"success": True}


@app.post("/api/knowledge/relationship")
async def add_relationship(body: dict):
    source = body.get("source", "")
    target = body.get("target", "")
    relationship = body.get("relationship", "")
    if not source or not target or not relationship:
        return {"success": False, "error": "source, target, and relationship required"}
    knowledge_graph.add_relationship(source, target, relationship)
    return {"success": True}


@app.delete("/api/knowledge")
async def clear_knowledge():
    knowledge_graph.clear()
    return {"success": True}


# ---------------------------------------------------------------------------
# Files
# ---------------------------------------------------------------------------

@app.get("/api/files")
async def list_files():
    return {"files": fm.list_files()}


@app.get("/api/files/{path:path}")
async def read_file(path: str):
    content = fm.read_file(path)
    return {"path": path, "content": content}


@app.post("/api/files/{path:path}")
async def write_file_endpoint(path: str, body: dict):
    if not validate_path(path):
        return {"success": False, "error": "Invalid file path"}
    body = validate_json(body)
    content = body.get("content", "")
    result = fm.write_file(path, content)
    return result


@app.delete("/api/files/{path:path}")
async def delete_file_endpoint(path: str):
    return fm.delete_file(path)


# ---------------------------------------------------------------------------
# Agents
# ---------------------------------------------------------------------------

@app.post("/api/agents/reset")
async def reset_agents():
    orchestrator.reset()
    return {"status": "ok", "message": "Agent state reset"}


@app.get("/api/skills")
async def list_skills():
    return {"skills": skill_library.get_available_skills()}


@app.post("/api/skills/load")
async def load_skills():
    loaded = await skill_library.load_all()
    return {"status": "ok", "loaded": len(loaded)}


# ---------------------------------------------------------------------------
# Sessions & Memory
# ---------------------------------------------------------------------------

@app.get("/api/sessions")
async def list_sessions():
    return {"sessions": session_manager.list_sessions()}


@app.get("/api/sessions/{session_id}")
async def get_session(session_id: str):
    session = session_manager.get_session(session_id)
    if not session:
        return {"error": "Session not found"}
    return {"session": session}


@app.get("/api/sessions/{session_id}/history")
async def get_session_history(session_id: str):
    try:
        history = await vector_store.get_session_history(session_id)
        return {"history": history}
    except Exception:
        return {"history": []}


@app.get("/api/memory/search")
async def search_memory(q: str, entity_type: str = ""):
    try:
        results = await vector_store.search_knowledge(q, entity_type=entity_type or None)
        return {"results": results}
    except Exception:
        return {"results": []}


@app.get("/api/memory/stats")
async def memory_stats():
    return vector_store.get_stats()


# ---------------------------------------------------------------------------
# Sandbox
# ---------------------------------------------------------------------------

@app.post("/api/sandbox/run")
async def sandbox_run(body: dict):
    code = body.get("code", "")
    language = body.get("language", "python")
    timeout = body.get("timeout", 30)
    return await sandbox.run_code(code=code, language=language, timeout=timeout)


@app.post("/api/sandbox/serve")
async def sandbox_serve(body: dict):
    html = body.get("html", "")
    port = body.get("port", 8080)
    return await sandbox.serve_html(html=html, port=port)


@app.delete("/api/sandbox/{container_id}")
async def sandbox_stop(container_id: str):
    return await sandbox.stop_sandbox(container_id)


@app.get("/api/sandbox")
async def sandbox_list():
    sandboxes = await sandbox.list_sandboxes()
    return {"sandboxes": sandboxes}


# ---------------------------------------------------------------------------
# Terminal WebSocket
# ---------------------------------------------------------------------------

@app.websocket("/ws/terminal")
async def websocket_terminal(websocket: WebSocket):
    await websocket.accept()
    try:
        result = await terminal.start()
        await websocket.send_json({"type": "started", **result})
        if result.get("status") == "error":
            await websocket.send_json({"type": "output", "data": f"[error] {result.get('message', 'Failed to start terminal')}\n"})
            await websocket.close()
            return
        while True:
            try:
                data = await websocket.receive_text()
            except WebSocketDisconnect:
                break
            payload = json.loads(data)
            action = payload.get("action", "execute")
            if action == "execute":
                command = payload.get("command", "")
                try:
                    async for output in terminal.execute(command):
                        await websocket.send_json({"type": "output", "data": output})
                except Exception as e:
                    await websocket.send_json({"type": "output", "data": f"[error] {e}\n"})
                await websocket.send_json({"type": "prompt", "cwd": terminal._cwd})
            elif action == "stop":
                await terminal.stop()
                await websocket.send_json({"type": "stopped"})
            elif action == "start":
                result = await terminal.start()
                await websocket.send_json({"type": "started", **result})
    except WebSocketDisconnect:
        log.info("Client disconnected from terminal")
    except Exception as e:
        log.error("Terminal WS error: %s", e)
    finally:
        try:
            await terminal.stop()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Chat WebSocket
# ---------------------------------------------------------------------------

@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    await websocket.accept()
    session_id = session_manager.create_session()
    orchestrator.set_session(session_id)

    welcome = {
        "type": "session",
        "session_id": session_id,
        "content": f"Welcome to ForgeKit v2.0. Describe what you want to build and I'll guide you through the full development workflow.",
    }
    await websocket.send_json(welcome)

    try:
        while True:
            data = await websocket.receive_text()
            payload = json.loads(data)
            message = payload.get("content", "")
            action = payload.get("action", "chat")

            if action == "reset":
                orchestrator.reset()
                workflow.reset()
                session_id = session_manager.create_session()
                orchestrator.set_session(session_id)
                await websocket.send_json({
                    "type": "message",
                    "agent": "System",
                    "content": f"State reset. New session: {session_id}",
                    "role": "assistant",
                })
                continue

            if action == "status":
                await websocket.send_json({
                    "type": "status",
                    "llm": llm.status,
                    "agents": [a["id"] for a in skills.get_all()],
                    "files": list(fm.list_files().keys()),
                    "memory": vector_store.get_stats(),
                    "session_id": session_id,
                    "workflow": workflow.status,
                })
                continue

            if action == "write_file":
                path = payload.get("path", "")
                content = payload.get("content", "")
                result = fm.write_file(path, content)
                await websocket.send_json({"type": "file_written", **result})
                continue

            agent_override = payload.get("agent", "")

            await websocket.send_json({
                "type": "user_message",
                "role": "user",
                "content": message,
                "agent": "You",
            })

            async for event in orchestrator.route_message(message, agent_override=agent_override):
                await websocket.send_json(event)

    except WebSocketDisconnect:
        log.info("Client disconnected from chat (session=%s)", session_id)
    except Exception as e:
        log.error("Chat WS error: %s", e)
        try:
            await websocket.send_json({"type": "error", "content": str(e)})
        except Exception:
            pass
    finally:
        try:
            await session_manager.close_session(session_id)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Git / GitHub
# ---------------------------------------------------------------------------

WORKSPACE = str(github.workspace)

@app.post("/api/git/clone")
async def git_clone(body: dict):
    url = body.get("url", "")
    target_dir = body.get("target_dir", "")
    if not url:
        return {"success": False, "stderr": "url is required"}
    return github.clone(url, target_dir)

@app.post("/api/git/init")
async def git_init(body: dict):
    path = body.get("path", "")
    return github.init(path)

@app.post("/api/git/commit")
async def git_commit(body: dict):
    path = body.get("path", "")
    message = body.get("message", "")
    files = body.get("files")
    if not message:
        return {"success": False, "stderr": "message is required"}
    return github.commit(path, message, files)

@app.post("/api/git/push")
async def git_push(body: dict):
    path = body.get("path", "")
    remote = body.get("remote", "origin")
    branch = body.get("branch", "main")
    return github.push(path, remote, branch)

@app.post("/api/git/pull")
async def git_pull(body: dict):
    path = body.get("path", "")
    remote = body.get("remote", "origin")
    return github.pull(path, remote)

@app.get("/api/git/status")
async def git_status():
    return github.status("")

@app.get("/api/git/log")
async def git_log(limit: int = 10):
    return github.log("", limit)

@app.get("/api/git/diff")
async def git_diff():
    return github.diff("")

@app.post("/api/git/branch")
async def git_branch(body: dict):
    path = body.get("path", "")
    name = body.get("name", "")
    if not name:
        return {"success": False, "stderr": "name is required"}
    return github.create_branch(path, name)


# ---------------------------------------------------------------------------
# Browser Testing
# ---------------------------------------------------------------------------

@app.post("/api/browser/screenshot")
async def browser_screenshot(body: dict):
    url = body.get("url", "")
    width = body.get("width", 1280)
    height = body.get("height", 720)
    if not url:
        return {"success": False, "error": "url is required"}
    return await browser.screenshot(url=url, width=width, height=height)

@app.post("/api/browser/evaluate")
async def browser_evaluate(body: dict):
    url = body.get("url", "")
    script = body.get("script", "")
    if not url or not script:
        return {"success": False, "error": "url and script are required"}
    return await browser.evaluate_js(url=url, script=script)

@app.post("/api/browser/test")
async def browser_test(body: dict):
    url = body.get("url", "")
    checks = body.get("checks", [])
    if not url:
        return {"success": False, "error": "url is required"}
    return await browser.test_url(url=url, checks=checks)

@app.post("/api/browser/logs")
async def browser_logs(body: dict):
    url = body.get("url", "")
    duration = body.get("duration", 3.0)
    if not url:
        return {"success": False, "error": "url is required"}
    return await browser.get_console_logs(url=url, duration=duration)


# ---------------------------------------------------------------------------
# Users / Projects / Comments / Plugins / VS Code
# ---------------------------------------------------------------------------

@app.post("/api/users")
async def create_user(body: dict):
    username = body.get("username", "")
    email = body.get("email", "")
    role = body.get("role", "developer")
    if not username or not email:
        return {"error": "username and email are required"}
    return await collab.create_user(username, email, role)

@app.get("/api/users")
async def list_users():
    return {"users": await collab.list_users()}

@app.get("/api/users/{user_id}")
async def get_user(user_id: str):
    user = await collab.get_user(user_id)
    if not user:
        return {"error": "User not found"}
    return user

@app.post("/api/projects")
async def create_project(body: dict):
    name = body.get("name", "")
    description = body.get("description", "")
    owner_id = body.get("owner_id", "")
    if not name or not owner_id:
        return {"error": "name and owner_id are required"}
    return await collab.create_project(name, description, owner_id)

@app.get("/api/projects")
async def list_projects():
    return {"projects": await collab.list_projects()}

@app.get("/api/projects/{project_id}")
async def get_project(project_id: str):
    project = await collab.get_project(project_id)
    if not project:
        return {"error": "Project not found"}
    return project

@app.post("/api/comments")
async def add_comment(body: dict):
    file_path = body.get("file_path", "")
    line_number = body.get("line_number", 0)
    content = body.get("content", "")
    author_id = body.get("author_id", "")
    if not file_path or not content or not author_id:
        return {"error": "file_path, content, and author_id are required"}
    return await collab.add_comment(file_path, line_number, content, author_id)

@app.get("/api/comments")
async def get_comments(file_path: str = ""):
    return {"comments": await collab.get_comments(file_path or None)}

@app.put("/api/comments/{comment_id}/resolve")
async def resolve_comment(comment_id: int):
    return await collab.resolve_comment(comment_id)

@app.post("/api/sessions/{session_id}/share")
async def share_session(session_id: str, body: dict):
    user_id = body.get("user_id", "")
    permission = body.get("permission", "read")
    if not user_id:
        return {"error": "user_id is required"}
    return await collab.share_session(session_id, user_id, permission)

@app.get("/api/sessions/shared/{user_id}")
async def get_shared_sessions(user_id: str):
    return {"sessions": await collab.get_shared_sessions(user_id)}

from .services.plugin_manager import plugin_manager

@app.get("/api/plugins")
async def list_plugins():
    return {"plugins": plugin_manager.list_plugins()}

@app.post("/api/plugins")
async def register_plugin_endpoint(body: dict):
    name = body.get("name", "")
    if not name:
        return {"success": False, "error": "name is required"}
    config = {k: v for k, v in body.items() if k != "name"}
    return plugin_manager.register_plugin(name, config)

@app.delete("/api/plugins/{name}")
async def unregister_plugin(name: str):
    return plugin_manager.unregister_plugin(name)

@app.post("/api/plugins/{plugin_name}/tools/{tool_name}")
async def execute_plugin_tool(plugin_name: str, tool_name: str, body: dict):
    params = body.get("params", body)
    return plugin_manager.execute_tool(plugin_name, tool_name, params)

@app.post("/api/plugins/reload")
async def reload_plugins():
    return plugin_manager.reload_plugins()

@app.get("/api/plugins/mcp")
async def mcp_tools():
    return {"tools": plugin_manager.to_mcp_tools()}

from .services.vscode_service import vscode

@app.post("/api/vscode/open")
async def vscode_open(body: dict):
    path = body.get("path", "")
    return vscode.open_in_vscode(path)

@app.get("/api/vscode/browser")
async def vscode_browser(path: str = ""):
    return vscode.open_in_browser(path)

@app.get("/api/vscode/workspace-info")
async def vscode_workspace_info(path: str = ""):
    return vscode.get_workspace_info(path)


# ---------------------------------------------------------------------------
# Serve frontend static files (production)
# ---------------------------------------------------------------------------

NEXT_BUILD = Path(__file__).parent.parent.parent / "web" / ".next"
if NEXT_BUILD.exists():
    STATIC_DIR = NEXT_BUILD / "static"
    if STATIC_DIR.exists():
        app.mount("/_next/static", StaticFiles(directory=str(STATIC_DIR)), name="next-static")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        file_path = NEXT_BUILD / "server" / "app" / full_path
        if file_path.is_file():
            return FileResponse(str(file_path))
        index = NEXT_BUILD / "server" / "app" / "index.html"
        if index.is_file():
            return FileResponse(str(index))
        return {"message": "ForgeKit API v2.0", "docs": "/docs"}
