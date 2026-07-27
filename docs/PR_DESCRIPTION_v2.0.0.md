# [PR #2] 🚀 Release: ForgeKit v2.0 — LangGraph StateGraph Workflow, LangChain BYOK & atoms.dev UI

> **Repository**: [https://github.com/developer-Harsh-Z/ForgeKit.git](https://github.com/developer-Harsh-Z/ForgeKit.git)  
> **Release Version**: `v2.0.0`

---

## 📋 Summary of Changes

This Pull Request elevates **ForgeKit** to **v2.0**, introducing major architectural upgrades to the multi-agent AI engine and web IDE:

1. **LangGraph StateGraph Workflow (`workflow.py` & `agents.py`)**:
   - Replaced the custom orchestrator with a formal `LangGraph` StateGraph defining the full pipeline graph with nodes and conditional edges.
   - `graph.ainvoke()` drives execution in `agents.py` through:  
     `PM` → `wait_approval` → `architect` → `developer` → `tester` → `reviewer` → `devops` → `complete`
   - Leverages LangGraph's `MemorySaver` checkpointer to persist state across turns and user approvals.
2. **LangChain BYOK Engine (`llm.py`)**:
   - Uses LangChain chat models (`ChatOpenAI`, `ChatAnthropic`, `ChatOllama`) instantiated dynamically via `_get_chat_model()`.
   - Calls `model.ainvoke()` for synchronous completions and `model.astream()` for real-time streaming.
   - Formats messages with LangChain primitives (`HumanMessage`, `SystemMessage`, `AIMessage`).
   - FreeLLMAPI and Google Gemini fall back cleanly to raw `httpx` async calls where LangChain integrations are not required.
3. **NetworkX Knowledge Graph**: Added NetworkX semantic graph context for real-time project dependency and decision tracking.
4. **atoms.dev-Style UI & 61+ Playwright Tests**: Enhanced IDE layout with pop-out preview windows, dockable resizable terminal, workflow progress bar, and comprehensive E2E test coverage.

---

## 🌟 Key Highlights & Architectural Additions

### 1. 🔄 LangGraph StateGraph Pipeline (`apps/server/app/services/workflow.py`)
- **Graph Definition**: Explicit `StateGraph` in `workflow.py` with state transitions, conditional edges, and fallback recovery.
- **Node Lifecycle**:
  - **PM Agent**: Interprets requirements and establishes project scope.
  - **Architect Agent**: Generates structural JSON architecture and data models.
  - **Developer Agent**: Synthesizes and edits multi-file codebases.
  - **Tester Agent**: Generates and validates E2E browser and unit tests.
  - **Reviewer Agent**: Audits diffs, checks code quality, and verifies edge cases.
  - **DevOps Agent**: Emits Docker, Docker Compose, and deployment scripts.
- **State Checkpointing**: `MemorySaver` checkpointer ensures resilient execution across asynchronous approval gates.

### 2. 🔑 LangChain BYOK Multi-Model Integration (`apps/server/app/services/llm.py`)
- **Unified Provider API**: Standardized AI interactions using LangChain (`langchain-core`, `langchain-openai`, `langchain-anthropic`, `langchain-ollama`).
- **Dynamic Model Loading**: `_get_chat_model()` initializes `ChatOpenAI`, `ChatAnthropic`, or `ChatOllama` based on user BYOK credentials.
- **Intelligent Fallbacks**: FreeLLMAPI and Google Gemini utilize raw async `httpx` fallback handlers.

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
- [x] `apps/server/app/services/workflow.py` (LangGraph StateGraph workflow & MemorySaver)
- [x] `apps/server/app/services/llm.py` (LangChain BYOK multi-provider router & httpx fallback)
- [x] `apps/server/app/services/agents.py` (`graph.ainvoke()` node execution)
- [x] `apps/web` (atoms.dev UI layout, pop-out preview, BYOK settings modal)
- [x] `README.md` (Updated for v2.0 features, badges, and LangGraph/LangChain deep dive)

---

## 🧪 Verification Plan & Results
```bash
# Run all 61+ Playwright E2E tests
npx playwright test
```
- **Test Output**: All 61+ Playwright tests passed.
- **Verification**: Confirmed LangGraph 6-phase pipeline transitions and BYOK key persistence.
