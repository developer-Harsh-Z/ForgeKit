'use client';

import { useState, useCallback, useEffect, useRef } from 'react';
import Header from '@/components/layout/Header';
import FileTree from '@/components/filetree/FileTree';
import CodeEditor from '@/components/editor/CodeEditor';
import PreviewPanel from '@/components/preview/PreviewPanel';
import TerminalPanel from '@/components/terminal/TerminalPanel';
import ChatPanel from '@/components/chat/ChatPanel';
import SettingsPanel from '@/components/settings/SettingsPanel';
import {
  MessageSquare, Code, Eye, Terminal as TerminalIcon, Settings, GitBranch,
  PanelLeftClose, PanelLeftOpen, ChevronDown, X, Maximize2, Minimize2,
} from 'lucide-react';

const API = 'http://localhost:8001';

const DEFAULT_FILES: Record<string, string> = {
  'index.html': `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>My App</title>
  <link rel="stylesheet" href="styles.css">
</head>
<body>
  <div class="container">
    <h1>Welcome to ForgeKit</h1>
    <p>Describe what you want to build and watch it come to life.</p>
  </div>
</body>
</html>`,
  'styles.css': `* { margin: 0; padding: 0; box-sizing: border-box; }
body {
  font-family: 'Segoe UI', system-ui, sans-serif;
  background: #0a0a0f;
  color: #e2e8f0;
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
}
.container { text-align: center; padding: 3rem; }
h1 {
  font-size: 2.5rem;
  margin-bottom: 1rem;
  background: linear-gradient(90deg, #3b82f6, #a855f7);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
}
p { color: #94a3b8; margin-bottom: 2rem; }`,
};

type RightPanel = 'preview' | 'editor' | 'split';

export default function IDELayout() {
  const [files, setFiles] = useState<Record<string, string>>(DEFAULT_FILES);
  const [activeFile, setActiveFile] = useState('index.html');
  const [rightPanel, setRightPanel] = useState<RightPanel>('preview');
  const [showTerminal, setShowTerminal] = useState(false);
  const [showSettings, setShowSettings] = useState(false);
  const [showFileTree, setShowFileTree] = useState(true);
  const [showChat, setShowChat] = useState(true);
  const [chatWidth, setChatWidth] = useState(380);
  const [terminalHeight, setTerminalHeight] = useState(240);
  const [llmStatus, setLlmStatus] = useState<any>(undefined);
  const [memoryCount, setMemoryCount] = useState(0);
  const [sessionId, setSessionId] = useState<string>('');
  const [workflowStatus, setWorkflowStatus] = useState<any>(null);
  const fetchedRef = useRef(false);
  const resizeRef = useRef<HTMLDivElement>(null);
  const termResizeRef = useRef<HTMLDivElement>(null);
  const isDragging = useRef(false);
  const isTermDragging = useRef(false);

  useEffect(() => {
    if (fetchedRef.current) return;
    fetchedRef.current = true;

    fetch(`${API}/api/health`)
      .then((r) => r.json())
      .then((data) => {
        if (data.llm) setLlmStatus(data.llm);
        if (data.memory) setMemoryCount((data.memory.conversations || 0) + (data.memory.knowledge || 0));
        if (data.session_id) setSessionId(data.session_id);
        if (data.workflow) setWorkflowStatus(data.workflow);
      })
      .catch(() => {});

    fetch(`${API}/api/files`)
      .then((r) => r.json())
      .then((data) => {
        if (data.files && Object.keys(data.files).length > 0) {
          setFiles((prev) => ({ ...prev, ...data.files }));
        }
      })
      .catch(() => {});
  }, []);

  const handleFileChange = useCallback(
    (content: string) => {
      setFiles((prev) => ({ ...prev, [activeFile]: content }));
    },
    [activeFile],
  );

  const handleAgentFileUpdate = useCallback((path: string, content: string) => {
    setFiles((prev) => ({ ...prev, [path]: content }));
    setActiveFile(path);
  }, []);

  const handleSessionUpdate = useCallback((sid: string) => {
    setSessionId(sid);
  }, []);

  const handleWorkflowUpdate = useCallback((status: any) => {
    setWorkflowStatus(status);
  }, []);

  const handleNewFile = useCallback(() => {
    const name = prompt('Enter file name:');
    if (name && !files[name]) {
      setFiles((prev) => ({ ...prev, [name]: '' }));
      setActiveFile(name);
    }
  }, [files]);

  const handleDeleteFile = useCallback(
    (filename: string) => {
      if (Object.keys(files).length <= 1) return;
      if (!confirm(`Delete ${filename}?`)) return;
      setFiles((prev) => {
        const next = { ...prev };
        delete next[filename];
        return next;
      });
      if (activeFile === filename) {
        setActiveFile(Object.keys(files).find((f) => f !== filename) || '');
      }
    },
    [files, activeFile],
  );

  // Chat panel resize via drag
  const handleChatResizeStart = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    isDragging.current = true;
    const startX = e.clientX;
    const startWidth = chatWidth;

    const handleMove = (e: MouseEvent) => {
      if (!isDragging.current) return;
      const delta = startX - e.clientX;
      const newWidth = Math.max(280, Math.min(600, startWidth + delta));
      setChatWidth(newWidth);
    };
    const handleUp = () => {
      isDragging.current = false;
      document.removeEventListener('mousemove', handleMove);
      document.removeEventListener('mouseup', handleUp);
    };
    document.addEventListener('mousemove', handleMove);
    document.addEventListener('mouseup', handleUp);
  }, [chatWidth]);

  // Terminal resize via drag
  const handleTermResizeStart = useCallback((e: React.MouseEvent) => {
    e.preventDefault();
    isTermDragging.current = true;
    const startY = e.clientY;
    const startH = terminalHeight;

    const handleMove = (e: MouseEvent) => {
      if (!isTermDragging.current) return;
      const delta = startY - e.clientY;
      const newH = Math.max(120, Math.min(500, startH + delta));
      setTerminalHeight(newH);
    };
    const handleUp = () => {
      isTermDragging.current = false;
      document.removeEventListener('mousemove', handleMove);
      document.removeEventListener('mouseup', handleUp);
    };
    document.addEventListener('mousemove', handleMove);
    document.addEventListener('mouseup', handleUp);
  }, [terminalHeight]);

  return (
    <div className="flex flex-col h-screen bg-[#0a0a0f] text-slate-200 select-none">
      {/* Header */}
      <Header
        llmStatus={llmStatus}
        memoryCount={memoryCount}
        sessionId={sessionId}
        workflowStatus={workflowStatus}
        onSettings={() => setShowSettings(true)}
      />

      <div className="flex flex-1 min-h-0">
        {/* Left: Chat Panel */}
        {showChat && (
          <>
            <div
              className="flex flex-col border-r border-slate-800 bg-[#0d1117] shrink-0"
              style={{ width: chatWidth }}
            >
              <ChatPanel
                onFileUpdate={handleAgentFileUpdate}
                onSessionUpdate={handleSessionUpdate}
                onWorkflowUpdate={handleWorkflowUpdate}
              />
            </div>
            <div
              ref={resizeRef}
              className="w-1 bg-transparent hover:bg-blue-500/50 cursor-col-resize shrink-0 transition-colors"
              onMouseDown={handleChatResizeStart}
            />
          </>
        )}

        {/* Center: Main area */}
        <div className="flex flex-col flex-1 min-w-0">
          {/* Toolbar */}
          <div className="flex items-center h-9 px-2 border-b border-slate-800 bg-[#0d1117] shrink-0 gap-1">
            <button
              onClick={() => setShowChat(!showChat)}
              className={`p-1.5 rounded transition-colors ${
                showChat ? 'bg-slate-700/50 text-white' : 'text-slate-500 hover:bg-slate-800 hover:text-slate-300'
              }`}
              title="Toggle Chat"
            >
              <MessageSquare className="w-3.5 h-3.5" />
            </button>

            <div className="w-px h-4 bg-slate-800 mx-1" />

            <button
              onClick={() => setRightPanel('preview')}
              className={`flex items-center gap-1 px-2 py-1 rounded text-xs transition-colors ${
                rightPanel === 'preview' || rightPanel === 'split'
                  ? 'bg-slate-700/50 text-white'
                  : 'text-slate-500 hover:bg-slate-800 hover:text-slate-300'
              }`}
            >
              <Eye className="w-3 h-3" />
              Preview
            </button>
            <button
              onClick={() => setRightPanel('editor')}
              className={`flex items-center gap-1 px-2 py-1 rounded text-xs transition-colors ${
                rightPanel === 'editor'
                  ? 'bg-slate-700/50 text-white'
                  : 'text-slate-500 hover:bg-slate-800 hover:text-slate-300'
              }`}
            >
              <Code className="w-3 h-3" />
              Code
            </button>
            <button
              onClick={() => setRightPanel('split')}
              className={`flex items-center gap-1 px-2 py-1 rounded text-xs transition-colors ${
                rightPanel === 'split'
                  ? 'bg-slate-700/50 text-white'
                  : 'text-slate-500 hover:bg-slate-800 hover:text-slate-300'
              }`}
            >
              <span className="text-[10px]">Split</span>
            </button>

            <div className="w-px h-4 bg-slate-800 mx-1" />

            <button
              onClick={() => setShowFileTree(!showFileTree)}
              className={`p-1.5 rounded transition-colors ${
                showFileTree ? 'bg-slate-700/50 text-white' : 'text-slate-500 hover:bg-slate-800 hover:text-slate-300'
              }`}
              title="Toggle Files"
            >
              <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z" />
              </svg>
            </button>

            <div className="flex-1" />

            {/* File tabs */}
            <div className="flex items-center overflow-x-auto max-w-[400px]">
              {Object.keys(files).slice(0, 8).map((filename) => (
                <button
                  key={filename}
                  onClick={() => setActiveFile(filename)}
                  className={`px-2 py-1 text-[11px] border-r border-slate-800 transition-colors whitespace-nowrap ${
                    activeFile === filename
                      ? 'bg-[#0a0a0f] text-white'
                      : 'text-slate-500 hover:bg-slate-800/50 hover:text-slate-300'
                  }`}
                >
                  {filename}
                </button>
              ))}
            </div>

            <div className="flex-1" />

            <button
              onClick={() => setShowTerminal(!showTerminal)}
              className={`p-1.5 rounded transition-colors ${
                showTerminal ? 'bg-slate-700/50 text-white' : 'text-slate-500 hover:bg-slate-800 hover:text-slate-300'
              }`}
              title="Toggle Terminal"
            >
              <TerminalIcon className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => setShowSettings(true)}
              className="p-1.5 rounded text-slate-500 hover:bg-slate-800 hover:text-slate-300 transition-colors"
              title="Settings"
            >
              <Settings className="w-3.5 h-3.5" />
            </button>
          </div>

          {/* Content area */}
          <div className="flex flex-1 min-h-0">
            {/* File tree sidebar */}
            {showFileTree && (
              <div className="w-48 border-r border-slate-800 bg-[#0d1117] shrink-0 overflow-hidden">
                <FileTree
                  files={files}
                  activeFile={activeFile}
                  onSelect={setActiveFile}
                  onNewFile={handleNewFile}
                  onDeleteFile={handleDeleteFile}
                />
              </div>
            )}

            {/* Right panel area */}
            <div className="flex flex-col flex-1 min-w-0">
              {/* Editor / Preview */}
              <div className="flex flex-1 min-h-0">
                {(rightPanel === 'editor' || rightPanel === 'split') && (
                  <div className={`${rightPanel === 'split' ? 'w-1/2 border-r border-slate-800' : 'flex-1'} flex flex-col min-w-0`}>
                    <div className="flex-1 min-h-0">
                      <CodeEditor
                        filename={activeFile}
                        value={files[activeFile] || ''}
                        onChange={handleFileChange}
                      />
                    </div>
                  </div>
                )}
                {(rightPanel === 'preview' || rightPanel === 'split') && (
                  <div className={`${rightPanel === 'split' ? 'w-1/2' : 'flex-1'} flex flex-col min-w-0`}>
                    <PreviewPanel files={files} activeFile={activeFile} />
                  </div>
                )}
              </div>

              {/* Terminal */}
              {showTerminal && (
                <>
                  <div
                    className="h-1 bg-transparent hover:bg-blue-500/50 cursor-row-resize shrink-0 transition-colors"
                    onMouseDown={handleTermResizeStart}
                  />
                  <div className="border-t border-slate-800 shrink-0" style={{ height: terminalHeight }}>
                    <TerminalPanel />
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Settings Modal */}
      {showSettings && (
        <SettingsPanel onClose={() => setShowSettings(false)} />
      )}
    </div>
  );
}
