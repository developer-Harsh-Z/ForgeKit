<!--
  Thank you for contributing to ForgeKit!
  Please fill out the sections below to help us review and test your pull request efficiently.
-->

## 📋 Summary of Changes
<!-- Provide a clear and concise description of what this PR accomplishes. Mention any issues it resolves. -->
- 

## 🎯 Type of Change
<!-- Check all that apply using [x] -->
- [ ] 🚀 **New Feature** (non-breaking change which adds functionality)
- [ ] 🐛 **Bug Fix** (non-breaking change which fixes an issue)
- [ ] 💥 **Breaking Change** (fix or feature that would cause existing functionality to not work as expected)
- [ ] 📝 **Documentation** (updates to README, docs, or inline code comments)
- [ ] 💄 **UI/UX Polish** (styling, layouts, animations, or responsiveness)
- [ ] 🤖 **Agent / LLM Improvement** (agent prompts, orchestration, fallback logic, or memory)
- [ ] 🧪 **Tests** (adding or updating E2E or unit test suites)
- [ ] ⚙️ **CI/CD / Infrastructure** (Docker, GitHub Actions, scripts)

---

## 🏗️ Architectural Impact & Changed Components
<!-- Highlight which parts of the stack are affected by this change -->
- [ ] `apps/web` (Next.js 16 / React 19 Frontend)
- [ ] `apps/server` (FastAPI / Python 3.12 Backend)
- [ ] `apps/workspace` / `packages/shared`
- [ ] **AI Orchestrator / Agents** (`Architect`, `Developer`, `Frontend`, `Backend`, `Tester`, `Reviewer`, `Debugger`)
- [ ] **Vector Store / Memory** (`Qdrant`, `Cognee`, session persistence)

---

## 🧪 Verification Plan & Checklist
<!-- Describe how you tested this PR and verify the items below -->
- [ ] **Manual E2E Testing**: Verified interactive flows in the Web IDE (Chat, Editor, File Tree, Terminal, Preview).
- [ ] **Playwright Test Suite**: Ran `npx playwright test` with passing test results.
- [ ] **No Regression**: Confirmed existing agents and LLM routing (FreeLLMAPI + Ollama fallback) work as expected.
- [ ] **Code Quality**: Code follows repository formatting and TypeScript / Python linting standards.

### Test Command & Results
```bash
# Provide the commands run and summary of output
```

---

## 📸 Screenshots / Recordings (if applicable)
<!-- Add visual proof for UI or UX changes -->

---

## 🔗 Related Issues & Documentation
<!-- e.g. Closes #123, Refs #456 -->
- Closes #
