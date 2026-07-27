# ForgeKit — Implementation Plan

## Overview
Multi-agent AI development platform (like atoms.dev) that runs locally with:
- **FreeLLMAPI** — 28 free LLM providers, ~4B tokens/month
- **Ollama** — local SLM/LLM for fast tasks (tinyllama + nomic-embed-text)
- **awesome-agent-skills** — 1497+ agent skills from Anthropic, Google, Vercel, etc.
- **Cognee** — project knowledge graph
- **Qdrant** — vector store for semantic memory
- **Playwright** — browser testing (real Chromium + headless)
- **VS Code** — manual code editing

## Phase 1: Core IDE + 2 Agents ✅ DONE

- [x] Monorepo setup (npm workspaces)
- [x] Next.js 16 frontend with dark IDE layout
- [x] CodeMirror 6 editor with language support
- [x] xterm.js terminal
- [x] Chat panel (UI only)
- [x] File tree explorer
- [x] Preview panel (iframe)
- [x] FastAPI backend skeleton

## Phase 2: Multi-Agent Collaboration ✅ DONE

- [x] WebSocket chat — real-time streaming between frontend ↔ backend
- [x] LLM service — httpx-based router for FreeLLMAPI + Ollama + fallback
- [x] Architect Agent — requirements → architecture JSON
- [x] Developer Agent — architecture → code files
- [x] Frontend Coder Agent
- [x] Backend Coder Agent
- [x] Tester Agent
- [x] Code Reviewer Agent
- [x] Debugger Agent
- [x] Agent context passing and system prompts
- [x] Context windows and session management

## Phase 3: File Operations + Terminal ✅ DONE

- [x] Workspace files API (list, read, write, delete)
- [x] Agent-generated files appear in file tree
- [x] Write/open/undo events over WebSocket
- [x] File operation tracking per session
- [x] Built-in terminal with PTY subprocess management
- [x] `/` command routing (`/help`, `/clear`, `/status`)
- [x] Command history (up/down arrows)
- [x] Resize handling with FitAddon

## Phase 4: Task Pipeline + Memory ✅ DONE

- [x] TaskManager with 6-step pipeline: plan → select → execute → verify → route → complete
- [x] 5 specialized agents with retry logic
- [x] Task status tracking and progress indicators
- [x] Event system for task lifecycle
- [x] Qdrant vector store for semantic search
- [x] Session manager with JSON persistence
- [x] Knowledge extraction from completed sessions
- [x] Cross-session context retrieval
- [x] Memory panel in chat UI
- [x] nomic-embed-text embeddings (768-dim)
- [x] Docker Compose with 5 services

## Phase 5: Polish ✅ DONE

- [x] Smart agent routing (architect-first for vague messages)
- [x] Header with live LLM status, memory count, session ID
- [x] Agent selector dropdown in chat panel
- [x] Workspace file sync from backend
- [x] Proper backend logging (logging module)
- [x] Manual agent override in WebSocket API

---

## Phase 6: Database Persistence ⏳ NEXT

- [ ] PostgreSQL for persistent storage (replace JSON session files)
- [ ] User accounts and authentication
- [ ] Project history with full audit trail
- [ ] Shared sessions between team members

## Phase 7: Code Execution Sandbox ⏳

- [ ] Docker-based code execution for generated apps
- [ ] Real Chromium preview (not just iframe)
- [ ] Playwright integration for automated browser testing
- [ ] Live hot-reload preview

## Phase 8: Plugin System ⏳

- [ ] MCP (Model Context Protocol) tool integration
- [ ] Plugin marketplace for community skills
- [ ] Custom agent creation UI
- [ ] Skill hot-loading without restart

## Phase 9: Collaboration ⏳

- [ ] Real-time multi-user editing
- [ ] Role-based access control (admin, developer, viewer)
- [ ] Comment system on generated code
- [ ] GitHub integration (clone, commit, PR creation)

## Phase 10: Production ⏳

- [ ] DevOps Agent — Docker, K8s, deployment scripts
- [ ] Monitor Agent — metrics, logging, alerts
- [ ] Documentation Agent — auto-generate README, API docs
- [ ] VS Code integration (open in VS Code)
- [ ] Performance optimization — lazy loading, caching
- [ ] Security hardening — CSRF, XSS prevention

---

## Tech Stack

| Layer | Technology | Status |
|-------|-----------|--------|
| Frontend | Next.js 16 + React 19 + TypeScript | ✅ |
| Editor | CodeMirror 6 (@uiw/react-codemirror) | ✅ |
| Terminal | @xterm/xterm + FitAddon | ✅ |
| Styling | Tailwind CSS v4 | ✅ |
| Icons | lucide-react | ✅ |
| State | React hooks (useState/useRef/useCallback) | ✅ |
| Backend | FastAPI + Python 3.12 | ✅ |
| LLM Router | httpx → FreeLLMAPI + Ollama | ✅ |
| Vector DB | Qdrant (768-dim, nomic-embed-text) | ✅ |
| Embeddings | nomic-embed-text via Ollama | ✅ |
| Orchestration | Custom AgentOrchestrator | ✅ |
| Knowledge | Session-based + vector search | ✅ |
| Cache/Queue | Redis | ⏳ Phase 6 |
| Database | PostgreSQL (asyncpg + SQLAlchemy) | ⏳ Phase 6 |
| Testing | Playwright + pytest | ⏳ Phase 7 |

## Running Locally

```bash
# Prerequisites
docker ps  # Ensure divex-qdrant-1 and divex-ollama-1 are running

# Backend (port 8001)
cd forgekit/apps/server
..\..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8001

# Frontend (port 3000)
cd forgekit/apps/web
npm run dev

# Docker Compose (full stack)
cd forgekit
docker compose up -d
```
