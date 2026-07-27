# [PR #2] 🚀 Release: ForgeKit v2.0 — LangGraph StateGraph Workflow, LangChain BYOK & atoms.dev UI

> **Repository**: [https://github.com/developer-Harsh-Z/ForgeKit.git](https://github.com/developer-Harsh-Z/ForgeKit.git)  
> **Release Version**: `v2.0.0`

---

## 📋 Summary of Changes

This Pull Request elevates **ForgeKit** to **v2.0**, introducing major architectural upgrades to the multi-agent AI engine and web IDE:

1. **LangGraph StateGraph Workflow**: Replaced the custom orchestrator with a formal `LangGraph` StateGraph running a 6-phase autonomous pipeline (`PM` → `Architect` → `Developer` → `Tester` → `Reviewer` → `DevOps`).
2. **LangChain BYOK (Bring Your Own Key)**: Integrated LangChain multi-provider models (`ChatOpenAI`, `ChatAnthropic`, `ChatOllama`, Google Gemini, FreeLLMAPI) with full API key management and validation.
3. **NetworkX Knowledge Graph**: Added NetworkX semantic graph context for real-time project dependency and decision tracking.
4. **atoms.dev-Style UI & 61+ Playwright Tests**: Enhanced IDE layout with pop-out preview windows, dockable resizable terminal, workflow progress bar, and comprehensive E2E test coverage.

---

## 🌟 Key Highlights & Architectural Additions

### 1. 🔄 LangGraph StateGraph Pipeline (`apps/server/app/services/workflow.py`)
- Re-architected multi-agent orchestration into an explicit `StateGraph` with state transitions, conditional edges, and fallback recovery.
- Supports 6 distinct workflow phases:
  - **PM Agent**: Interprets requirements and establishes project scope.
  - **Architect Agent**: Generates structural JSON architecture and data models.
  - **Developer Agent**: Synthesizes and edits multi-file codebases.
  - **Tester Agent**: Generates and validates E2E browser and unit tests.
  - **Reviewer Agent**: Audits diffs, checks code quality, and verifies edge cases.
  - **DevOps Agent**: Emits Docker, Docker Compose, and deployment scripts.

### 2. 🔑 LangChain BYOK Multi-Model Integration (`apps/server/app/services/llm.py`)
- Standardized AI interactions using LangChain (`langchain-core`, `langchain-openai`, `langchain-anthropic`, `langchain-ollama`).
- Added robust BYOK credential storage and validation for **OpenAI**, **Anthropic**, **Google Gemini**, **Ollama**, and **FreeLLMAPI**.

### 3. 🕸️ NetworkX Knowledge Graph (`apps/server/app/memory/knowledge_graph.py`)
- Combined **Qdrant** 768-dim vector embeddings with a **NetworkX** graph engine to track code dependencies, component relationships, and architectural decisions across sessions.

### 4. 🎨 atoms.dev-Style Frontend UI (`apps/web`)
- **Pop-out Preview**: Ability to detach live previews into standalone browser windows.
- **Dockable Terminal**: VS Code-style bottom-docked terminal with dynamic resize support.
- **Workflow Visualizer**: Real-time 6-phase pipeline progress indicator.
- **BYOK Settings Modal**: UI for configuring, testing, and storing personal API keys.

### 5. 🧪 61+ Playwright E2E Tests (`tests/`)
- Expanded automated regression suite to **61+ passing tests** across IDE layout, Chat Panel, Terminal, BYOK Settings, Git Panel, and Backend API health.

---

## 🏗️ Affected Components
- [x] `apps/server/app/services/workflow.py` (LangGraph StateGraph workflow)
- [x] `apps/server/app/services/llm.py` (LangChain BYOK multi-provider router)
- [x] `apps/server/app/services/agents.py` (Agent system prompts & LangGraph node handlers)
- [x] `apps/web` (atoms.dev UI layout, pop-out preview, BYOK settings modal)
- [x] `README.md` (Updated for v2.0 features, badges, and documentation)

---

## 🧪 Verification Plan & Results
```bash
# Run all 61+ Playwright E2E tests
npx playwright test
```
- **Test Output**: All 61+ Playwright tests passed.
- **Verification**: Confirmed LangGraph 6-phase pipeline transitions and BYOK key persistence.
