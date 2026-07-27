# ForgeKit — Development Log

## 2026-07-26 — Day 1: Project Initialization + Visible UI

### What was done

#### Project Structure
- [x] Created monorepo root with npm workspaces (`forgekit/`)
- [x] Created full directory skeleton: `apps/web/`, `apps/server/`, `packages/shared/`, `docs/`
- [x] Created `.gitignore` for Node.js + Python artifacts

#### Frontend (Next.js 16 + Tailwind v4)
- [x] Initialized Next.js 16.2.12 app with App Router, TypeScript, Tailwind
- [x] Installed all UI packages:
  - `@uiw/react-codemirror` + 7 language packs (JS, TS, Python, HTML, CSS, JSON, YAML, Markdown)
  - `@codemirror/theme-one-dark` (dark theme)
  - `@codesandbox/sandpack-react` (live preview)
  - `@xterm/xterm` + addons (terminal)
  - `lucide-react` (icons)
  - `zustand` (state management)
- [x] Created all UI components:
  - `Header.tsx` — top nav bar with ForgeKit branding, Run button, settings
  - `FileTree.tsx` — file explorer with create/delete, file type icons, active state
  - `CodeEditor.tsx` — CodeMirror 6 with language detection, dark theme, full setup
  - `PreviewPanel.tsx` — iframe preview with desktop/mobile toggle, refresh, open-in-new-tab
  - `TerminalPanel.tsx` — xterm.js with ForgeKit branding, ANSI colors, resize support
  - `ChatPanel.tsx` — agent chat with thinking state, messages, input
  - `IDELayout.tsx` — full IDE layout with tab bar, resizable panels
- [x] Set dark theme: `globals.css` with custom properties, scrollbar styling, xterm fixes
- [x] Build passed with zero TypeScript/build errors

#### Backend (FastAPI + Python)
- [x] Created Python 3.12 virtual environment
- [x] Installed: fastapi, uvicorn, sqlalchemy[asyncio], asyncpg, pydantic, pydantic-settings, httpx
- [x] Created `app/main.py` with CORS, health check, config endpoints
- [x] Created `run.py` entry point (port 8001 — port 8000 was in use)
- [x] Backend starts and serves `/api/health` correctly

### How to run
```bash
# Frontend
cd forgekit/apps/web
npx next dev --port 3000

# Backend
cd forgekit/apps/server
.venv\Scripts\python.exe -c "import uvicorn; uvicorn.run('app.main:app', host='0.0.0.0', port=8001)"
```

### Issues encountered
1. **Port 8000 already in use** — another service occupies it. Backend runs on 8001.
2. **`@radix-ui/react-resizable` doesn't exist** — removed, using CSS-based layout instead.
3. **litellm requires Rust/Cargo to build** — skipped, using httpx directly for LLM calls.
4. **Next.js 16 uses Tailwind v4** — `@import "tailwindcss"` instead of `@tailwind base;` directives.

---

## 2026-07-26 — Phases 2-5: Core Agents + IDE Panels

### What was done
- [x] **Phase 2**: Orchestrator + Architect + Frontend Coder agents with mock LLM responses
- [x] **Phase 3**: Backend Coder + Debugger agents, task queue system
- [x] **Phase 4**: File tree sidebar + Monaco code editor + split/resize layout
- [x] **Phase 5**: Chat panel with agent selection + real-time message rendering
- [x] Full WebSocket chat pipeline: frontend → backend → agent → stream back

---

## 2026-07-26 — Phases 6-7: Agent Collaboration + File Operations

### What was done
- [x] **Phase 6**: Context-aware agent collaboration
  - Agent context passing between agents
  - Context windows and session management
  - System prompts per agent role
- [x] **Phase 7**: File operations
  - Workspace files API (list, read, write, delete)
  - Agent-generated files appear in file tree
  - Write/open/undo events over WebSocket
  - File operation tracking per session
  - UI indicators for file changes

---

## 2026-07-26 — Phase 8: Built-in Terminal

### What was done
- [x] TerminalManager with PTY subprocess management (Windows `pwsh`)
- [x] WebSocket-based terminal streaming
- [x] `/` command routing (`/help`, `/clear`, `/status`)
- [x] Command history (up/down arrows)
- [x] Resize handling with FitAddon
- [x] ANSI color support and ForgeKit branding

---

## 2026-07-26 — Phase 9: Task Pipeline

### What was done
- [x] TaskManager with 6-step pipeline: plan → select → execute → verify → route → complete
- [x] 5 specialized agents with retry logic
- [x] Task status tracking and progress indicators
- [x] Event system for task lifecycle
- [x] Task queue with priority ordering

---

## 2026-07-26 — Phase 10: Agent Memory System

### What was done
- [x] Qdrant vector store for semantic search across conversations and knowledge
- [x] Session manager with JSON persistence at `apps/data/sessions/`
- [x] Knowledge extraction from completed sessions
- [x] Cross-session context retrieval (new queries pull relevant past conversations)
- [x] Memory panel in chat UI (cyan styling, brain icon)
- [x] API endpoints: `/api/sessions`, `/api/sessions/{id}`, `/api/memory/search`, `/api/memory/stats`
- [x] Ollama `nomic-embed-text` (274MB, 768-dim) for real embeddings
- [x] Fallback chain: nomic-embed-text → tinyllama → SHA-512 hash
- [x] Docker Compose with 5 services: backend, frontend, Ollama, Qdrant, Redis

---

## 2026-07-26 — Polish Pass

### What was done
- [x] **Agent routing** — Architect is now default for vague/short messages. Smart keyword detection with fallback chains. Reviewer/tester only on specific keywords.
- [x] **Header status** — Live indicators for LLM provider (Ollama/FreeLLM/Offline), memory entry count, session ID
- [x] **Chat panel** — Agent selector dropdown (Auto/Architect/Developer/Tester/Reviewer). Reset button. Animated streaming dots. Placeholder adapts to selected agent.
- [x] **IDE layout** — Fetches workspace files from backend on mount. Tab bar shows up to 12 files with scroll.
- [x] **Embeddings** — nomic-embed-text pulled and active. Qdrant collections at 768 dimensions.
- [x] **Backend logging** — All `print()` replaced with `logging.getLogger("forgekit")`. Proper log levels.
- [x] **WebSocket API** — Manual agent override via `"agent": "architect"` in chat payload.

---

### Current file structure
```
forgekit/
├── package.json
├── docker-compose.yml
├── .gitignore
├── apps/
│   ├── web/                            # Next.js 16 frontend
│   │   ├── src/
│   │   │   ├── app/
│   │   │   │   ├── layout.tsx
│   │   │   │   ├── page.tsx
│   │   │   │   └── globals.css
│   │   │   └── components/
│   │   │       ├── layout/
│   │   │       │   ├── Header.tsx          # Live LLM/memory/session status
│   │   │       │   ├── IDELayout.tsx       # Fetches workspace files, passes status
│   │   │       │   └── ResizablePanel.tsx
│   │   │       ├── filetree/
│   │   │       │   └── FileTree.tsx        # Syncs with backend workspace
│   │   │       ├── editor/
│   │   │       │   └── CodeEditor.tsx      # CodeMirror 6, 15 languages
│   │   │       ├── preview/
│   │   │       │   └── PreviewPanel.tsx
│   │   │       ├── terminal/
│   │   │       │   └── TerminalPanel.tsx   # xterm.js + WebSocket
│   │   │       ├── chat/
│   │   │       │   └── ChatPanel.tsx       # Agent selector, memory, streaming
│   │   │       ├── settings/
│   │   │       │   └── SettingsDialog.tsx
│   │   │       └── WelcomeModal.tsx
│   │   ├── Dockerfile
│   │   ├── AGENTS.md
│   │   └── package.json
│   └── server/                         # FastAPI backend
│       ├── app/
│       │   ├── main.py                 # 60+ API endpoints, WebSocket handlers
│       │   ├── database.py             # PostgreSQL (asyncpg), 7 tables
│       │   ├── security.py             # Rate limiting, CSRF, XSS, security headers
│       │   ├── config/
│       │   ├── services/
│       │   │   ├── agents.py           # Agent orchestrator, 10 agents, routing
│       │   │   ├── llm.py              # LLM router: FreeLLMAPI + Ollama + fallback
│       │   │   ├── files.py            # Workspace file manager
│       │   │   ├── skills.py           # Agent skill definitions (10 agents)
│       │   │   ├── skill_library.py    # Skill loader
│       │   │   ├── terminal_manager.py # PTY terminal management
│       │   │   ├── sandbox.py          # Docker code execution sandbox
│       │   │   ├── browser.py          # Playwright browser testing
│       │   │   ├── github_service.py   # Git operations (clone, commit, push)
│       │   │   ├── plugin_manager.py   # MCP plugin system
│       │   │   ├── collaboration.py    # Multi-user, comments, sharing
│       │   │   └── vscode_service.py   # VS Code integration
│       │   ├── agents/
│       │   │   ├── base.py             # BaseAgent, AgentRole, BaseTask
│       │   │   └── task_manager.py     # 6-step pipeline, queue, retry
│       │   └── memory/
│       │       ├── vector_store.py     # Qdrant + nomic-embed-text
│       │       ├── session.py          # Session persistence, knowledge extraction
│       │       └── knowledge_graph.py  # Simple + Cognee-style knowledge graphs
│       ├── workspace/                  # Generated files go here
│       ├── Dockerfile
│       └── requirements.txt
├── data/
│   └── sessions/                       # Persisted session JSON files
├── docs/
│   ├── development.log.md              # This file
│   └── implementation_plan.md
└── .venv/                              # Python virtual environment
```

### How to run
```bash
# Prerequisites: Docker with Qdrant + Ollama containers running
docker ps  # Should show divex-qdrant-1 and divex-ollama-1

# Backend (port 8001)
cd forgekit/apps/server
..\..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8001

# Frontend (port 3000)
cd forgekit/apps/web
npm run dev
```

### Available agents
| Agent | Trigger | Color |
|-------|---------|-------|
| architect | Default for vague requests, "plan", "design", "structure" | Purple |
| developer | "implement", "code", "build", "add function" | Green |
| tester | "test", "spec", "coverage", "qa" | Amber |
| reviewer | "review", "audit", "security", "refactor", "debug" | Red |
| devops | "docker", "deploy", "ci/cd", "kubernetes", "container" | Cyan |
| monitor | "monitor", "logging", "metrics", "alert", "dashboard" | Orange |
| docs | "documentation", "readme", "docs", "api docs", "changelog" | Lime |
| auto | User selects from dropdown — auto-routes | Blue |

### API Endpoints (60+)
| Category | Endpoints |
|----------|-----------|
| Core | health, config, csrf-token |
| Files | files, files/{path} |
| Agents | agents/reset, skills |
| Sessions | sessions, sessions/{id}, sessions/{id}/history |
| Memory | memory/search, memory/stats |
| Sandbox | sandbox/run, sandbox/serve, sandbox, sandbox/{id} |
| Browser | browser/screenshot, browser/evaluate, browser/test, browser/logs |
| Git | git/clone, git/init, git/commit, git/push, git/pull, git/status, git/log, git/diff, git/branch |
| Plugins | plugins, plugins/{name}, plugins/{name}/tools/{tool}, plugins/reload, plugins/mcp |
| Users | users, users/{id} |
| Projects | projects, projects/{id} |
| Comments | comments, comments/{id}/resolve |
| Sharing | sessions/{id}/share, sessions/shared/{user_id} |
| VS Code | vscode/open, vscode/browser, vscode/workspace-info |
| WebSocket | ws/chat, ws/terminal |
