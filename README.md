# ForgeKit — Open-Source Multi-Agent AI Development Platform

<div align="center">
  <h3>Build, architect, code, test, and deploy full-stack applications locally with autonomous AI agent collaboration.</h3>

  [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
  [![Next.js 16](https://img.shields.io/badge/Next.js-16-000000?style=flat&logo=next.js&logoColor=white)](https://nextjs.org/)
  [![React 19](https://img.shields.io/badge/React-19-61DAFB?style=flat&logo=react&logoColor=black)](https://react.dev/)
  [![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
  [![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
  [![Tailwind CSS v4](https://img.shields.io/badge/Tailwind-v4-38B2AC?style=flat&logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
  [![Docker Compose](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat&logo=docker&logoColor=white)](https://www.docker.com/)
  [![Playwright](https://img.shields.io/badge/Tests-Playwright-2EAD33?style=flat&logo=playwright&logoColor=white)](https://playwright.dev/)
</div>

---

## 🌟 What is ForgeKit?

**ForgeKit** is a local-first, privacy-focused, multi-agent AI development platform (inspired by platforms like Cursor, Bolt, and atoms.dev) that runs entirely on your machine. By combining a modern web IDE with an autonomous multi-agent backend pipeline, ForgeKit allows you to take raw product requirements and turn them into fully architected, coded, tested, and verifiable full-stack applications.

### Key Highlights
- **🔓 Local-First & Zero Lock-In**: Connect seamlessly to **Ollama** (`tinyllama` + `nomic-embed-text`) for fast, offline, privacy-preserved tasks, or harness **FreeLLMAPI** (28+ free LLM providers providing ~4B tokens/month) with automatic routing and fallback.
- **🤖 Autonomous Multi-Agent Pipeline**: An intelligent 6-step execution lifecycle (`Plan` → `Select` → `Execute` → `Verify` → `Route` → `Complete`) orchestrating specialized agents:
  - **Architect Agent** — Transforms requirements into structured architectural JSON specifications.
  - **Developer Agent** — Synthesizes clean, idiomatic code across multiple files.
  - **Frontend Coder Agent** — Specializes in Next.js 16, React 19, TypeScript, and responsive UI layouts.
  - **Backend Coder Agent** — Engineers robust FastAPI endpoints, data models, and database integrations.
  - **Tester Agent** — Generates automated browser and E2E tests using Playwright and pytest.
  - **Code Reviewer & Debugger Agents** — Autonomously audits diffs, inspects logs, diagnoses runtime errors, and applies patches.
- **🛠️ Integrated Developer Workspace**:
  - **CodeMirror 6 Editor**: Syntax-highlighted multi-file editor with instant file tree synchronization and write/undo events.
  - **Full PTY Terminal**: Built-in `@xterm/xterm` terminal with dynamic resizing (`FitAddon`), command history, and slash commands (`/help`, `/clear`, `/status`).
  - **Live Application Preview**: Interactive preview pane to verify UI changes in real-time.
- **🧠 Semantic Memory & Knowledge Graph**: Utilizes **Qdrant** vector store (768-dimensional embeddings via `nomic-embed-text`) and **Cognee** project knowledge graphs to maintain context across sessions and extract long-term repository learnings.
- **📚 1497+ Agent Skills Library**: Out-of-the-box compatibility with `awesome-agent-skills`, offering specialized capabilities across Anthropic, Google, Vercel, and community tools.

---

## 🏗️ Architecture & Technology Stack

ForgeKit is structured as a modular npm & Python monorepo separating frontend UI, backend orchestration, and workspace persistence.

```
forgekit/
├── apps/
│   ├── web/                # Next.js 16 + React 19 Frontend IDE (Port 3000)
│   ├── server/             # FastAPI + Python 3.12 Backend Orchestrator (Port 8001)
│   └── workspace/          # Local sandboxed workspace for generated projects
├── packages/
│   └── shared/             # Shared TypeScript interfaces & utilities
├── docs/                   # Implementation plans & development logs
├── tests/                  # Playwright E2E & API integration test suites
└── docker-compose.yml      # Complete containerized deployment stack
```

### Technology Matrix

| Component | Technology | Version / Description |
| :--- | :--- | :--- |
| **Frontend Framework** | Next.js + React | v16.2.12 / React v19.2.4 (App Router, TypeScript) |
| **Code Editor** | CodeMirror 6 | `@uiw/react-codemirror` with multi-language extensions |
| **Terminal Engine** | xterm.js | `@xterm/xterm` + `FitAddon` with real-time PTY subprocesses |
| **Styling & UI** | Tailwind CSS + Lucide | Tailwind CSS v4.3.3 + `lucide-react` modern iconography |
| **Backend API** | FastAPI + Python | FastAPI v0.115+ running on Python 3.12 (`asyncio` + WebSocket) |
| **AI Router** | Custom LLM Service | `httpx`-based router supporting FreeLLMAPI + Ollama + fallback |
| **Vector Database** | Qdrant | 768-dim semantic memory with `nomic-embed-text` |
| **E2E Testing** | Playwright | Full E2E browser automation and UI regression testing |

---

## 🚀 Getting Started

You can run ForgeKit either with **Docker Compose** (recommended for a full one-click stack) or locally using normal development servers.

### Option 1: One-Click Docker Compose (Recommended)
Ensure [Docker](https://www.docker.com/) and Docker Compose are installed on your system.

```bash
# Clone the repository
git clone https://github.com/developer-Harsh-Z/ForgeKit.git
cd forgekit

# Launch the entire multi-service stack (Frontend, Backend, Qdrant, Ollama)
docker compose up -d

# Check container status
docker ps
```
- Open **Web IDE**: [http://localhost:3000](http://localhost:3000)
- Open **Backend API Docs**: [http://localhost:8001/docs](http://localhost:8001/docs)

---

### Option 2: Local Development Setup

#### 1. Prerequisites
- **Node.js** v20+ and **npm** v10+
- **Python** 3.12+
- *(Optional)* **Ollama** running locally on port `11434` with `tinyllama` and `nomic-embed-text` models.

#### 2. Install Dependencies & Build Monorepo
```bash
# Install Node workspace dependencies
npm install

# Setup Python virtual environment for backend
cd apps/server
python -m venv .venv
# On Windows:
..\..\.venv\Scripts\activate
# On macOS/Linux:
# source .venv/bin/activate
pip install -r requirements.txt
```

#### 3. Start Development Servers
Run the concurrent dev script from the repository root:
```bash
npm run dev
```
Or start each service individually in separate terminal tabs:

**Backend Server (Port 8001):**
```bash
cd apps/server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --reload
```

**Frontend Web IDE (Port 3000):**
```bash
cd apps/web
npm run dev
```

---

## 💻 Working with the IDE

1. **Ask the Agents**: Type your prompt into the Chat Panel (e.g., *"Build a responsive Markdown note-taking app with dark mode and local storage"*).
2. **Observe Autonomous Routing**: Notice ForgeKit route vague prompts first to the **Architect Agent** to generate structural specs, then to **Developer / Frontend / Backend Agents** to emit clean code.
3. **Inspect the File Tree & Editor**: New files appear instantly in the file explorer. Open any file in the CodeMirror editor to review or manually modify the code.
4. **Use Integrated Terminal**: Toggle the built-in terminal to run tests, install packages, or execute custom shell commands.
5. **Preview & Verify**: Check the Preview Panel to interact with your live running application.

---

## 🧪 Testing & Verification

ForgeKit includes an extensive suite of automated tests covering backend API health, IDE UI components, and browser workflows.

```bash
# Run all Playwright E2E tests
npx playwright test

# View HTML test report
npx playwright show-report
```

---

## 🗺️ Roadmap & Project Status

- [x] **Phase 1: Core IDE & Editor** — Monorepo setup, dark IDE layout, CodeMirror 6, xterm.js terminal, file explorer.
- [x] **Phase 2: Multi-Agent Collaboration** — Real-time WebSocket chat, LLM router (FreeLLMAPI + Ollama), Architect / Developer / Tester / Reviewer / Debugger agents.
- [x] **Phase 3: File Operations & Terminal** — Full CRUD workspace file API, real-time sync, command history, `/` commands.
- [x] **Phase 4: Task Pipeline & Semantic Memory** — 6-step lifecycle pipeline, Qdrant vector store, Nomic 768-dim embeddings, Cognee knowledge graph extraction.
- [x] **Phase 5: Routing & UX Polish** — Smart agent routing, live header status, session management, manual agent overrides.
- [ ] **Phase 6: Database Persistence** — PostgreSQL storage for persistent user accounts, sessions, and project audit trails.
- [ ] **Phase 7: Sandbox Code Execution** — Docker-isolated execution containers for generated apps with live hot-reload preview.
- [ ] **Phase 8: Plugin & MCP Ecosystem** — Model Context Protocol (MCP) tool integration and community skill marketplace.
- [ ] **Phase 9: Team Collaboration** — Real-time multi-user editing, RBAC, comment threads, and direct GitHub PR integration.
- [ ] **Phase 10: DevOps Automation** — DevOps, Monitoring, and Documentation agents for automated CI/CD and K8s deployments.

---

## 🤝 Contributing

Contributions, issues, and feature requests are welcome!
1. Fork the project on GitHub.
2. Create your feature branch (`git checkout -b feature/amazing-feature`).
3. Commit your changes (`git commit -m 'feat: add amazing feature'`).
4. Push to your branch (`git push origin feature/amazing-feature`).
5. Open a **Pull Request**.

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](https://opensource.org/licenses/MIT) details for more information.

---

<div align="center">
  <b>Built with ❤️ by <a href="https://github.com/developer-Harsh-Z">developer-Harsh-Z</a> & the ForgeKit Contributors.</b>
</div>
