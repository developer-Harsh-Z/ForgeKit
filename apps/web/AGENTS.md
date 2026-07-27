<!-- BEGIN:nextjs-agent-rules -->
# This is NOT the Next.js you know

This version has breaking changes — APIs, conventions, and file structure may all differ from your training data. Read the relevant guide in `node_modules/next/dist/docs/` before writing any code. Heed deprecation notices.
<!-- END:nextjs-agent-rules -->

# ForgeKit Frontend Rules

## Tech Stack
- Next.js 16.2.12 with App Router
- React 19 + TypeScript
- Tailwind CSS v4 (`@import "tailwindcss"`)
- CodeMirror 6 (`@uiw/react-codemirror`)
- xterm.js (`@xterm/xterm`)
- lucide-react (icons)

## Conventions
- All components are `'use client'` (no server components for UI)
- Backend API at `http://localhost:8001`
- WebSocket at `ws://localhost:8001/ws/chat` and `ws://localhost:8001/ws/terminal`
- File paths are POSIX-style (forward slashes)
- No state management library — use React hooks (useState, useRef, useCallback)
- Dark theme only — colors from `#0a0a0f` (bg) to `#f8fafc` (text)

## File Structure
```
src/components/
├── layout/       Header.tsx, IDELayout.tsx, ResizablePanel.tsx
├── filetree/     FileTree.tsx
├── editor/       CodeEditor.tsx
├── preview/      PreviewPanel.tsx
├── terminal/     TerminalPanel.tsx
├── chat/         ChatPanel.tsx
├── settings/     SettingsDialog.tsx
└── WelcomeModal.tsx
```

## Build Check
```bash
cd apps/web
npm run build   # Must pass with zero errors before committing
```
