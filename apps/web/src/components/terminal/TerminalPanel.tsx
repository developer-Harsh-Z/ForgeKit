'use client';

import { useEffect, useRef, useCallback } from 'react';
import { Terminal } from '@xterm/xterm';
import { FitAddon } from '@xterm/addon-fit';
import '@xterm/xterm/css/xterm.css';

const WS_URL = 'ws://localhost:8001/ws/terminal';

export default function TerminalPanel() {
  const terminalRef = useRef<HTMLDivElement>(null);
  const termInstance = useRef<Terminal | null>(null);
  const wsRef = useRef<WebSocket | null>(null);
  const inputBuffer = useRef('');

  const connectTerminal = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;

    const ws = new WebSocket(WS_URL);
    wsRef.current = ws;

    ws.onopen = () => {
      const term = termInstance.current;
      if (term) {
        term.writeln('\x1b[32m[Connected to ForgeKit terminal]\x1b[0m');
        term.write('\x1b[32m❯\x1b[0m ');
      }
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      const term = termInstance.current;
      if (!term) return;

      switch (data.type) {
        case 'started':
          if (data.cwd) {
            term.writeln(`\x1b[90m  CWD: ${data.cwd}\x1b[0m`);
          }
          break;
        case 'output':
          term.write(data.data);
          break;
        case 'prompt':
          term.write('\x1b[32m❯\x1b[0m ');
          inputBuffer.current = '';
          break;
        case 'stopped':
          term.writeln('\x1b[33m[Terminal stopped]\x1b[0m');
          break;
        case 'error':
          term.writeln(`\x1b[31m[Error: ${data.data}]\x1b[0m`);
          term.write('\x1b[32m❯\x1b[0m ');
          break;
      }
    };

    ws.onclose = () => {
      const term = termInstance.current;
      if (term) {
        term.writeln('\x1b[33m[Disconnected — reconnecting...]\x1b[0m');
      }
      setTimeout(connectTerminal, 3000);
    };

    ws.onerror = () => {};
  }, []);

  useEffect(() => {
    if (!terminalRef.current || termInstance.current) return;

    const terminal = new Terminal({
      cursorBlink: true,
      fontSize: 13,
      fontFamily: '"Fira Code", "Cascadia Code", "JetBrains Mono", monospace',
      lineHeight: 1.4,
      theme: {
        background: '#0f172a',
        foreground: '#e2e8f0',
        cursor: '#3b82f6',
        cursorAccent: '#0f172a',
        selectionBackground: '#334155',
        black: '#0f172a',
        red: '#ef4444',
        green: '#22c55e',
        yellow: '#eab308',
        blue: '#3b82f6',
        magenta: '#a855f7',
        cyan: '#06b6d4',
        white: '#e2e8f0',
        brightBlack: '#475569',
        brightRed: '#f87171',
        brightGreen: '#4ade80',
        brightYellow: '#facc15',
        brightBlue: '#60a5fa',
        brightMagenta: '#c084fc',
        brightCyan: '#22d3ee',
        brightWhite: '#f8fafc',
      },
    });

    const fitAddon = new FitAddon();
    terminal.loadAddon(fitAddon);
    terminal.open(terminalRef.current);

    requestAnimationFrame(() => fitAddon.fit());

    terminal.writeln('\x1b[1;36m╔══════════════════════════════════╗\x1b[0m');
    terminal.writeln('\x1b[1;36m║     ForgeKit Terminal v0.1      ║\x1b[0m');
    terminal.writeln('\x1b[1;36m╚══════════════════════════════════╝\x1b[0m');
    terminal.writeln('');

    terminal.onData((data) => {
      const ws = wsRef.current;
      if (!ws || ws.readyState !== WebSocket.OPEN) return;

      if (data === '\r') {
        const cmd = inputBuffer.current;
        terminal.writeln('');
        if (cmd.trim()) {
          ws.send(JSON.stringify({ action: 'execute', command: cmd }));
        }
        inputBuffer.current = '';
      } else if (data === '\x7f') {
        if (inputBuffer.current.length > 0) {
          inputBuffer.current = inputBuffer.current.slice(0, -1);
          terminal.write('\b \b');
        }
      } else if (data >= ' ') {
        inputBuffer.current += data;
        terminal.write(data);
      }
    });

    termInstance.current = terminal;

    const resizeObserver = new ResizeObserver(() => {
      try { fitAddon.fit(); } catch {}
    });
    resizeObserver.observe(terminalRef.current);

    connectTerminal();

    return () => {
      resizeObserver.disconnect();
      wsRef.current?.close();
      terminal.dispose();
      termInstance.current = null;
    };
  }, [connectTerminal]);

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center px-3 py-2 border-b border-slate-800">
        <span className="text-xs text-slate-400 font-medium">Terminal</span>
      </div>
      <div ref={terminalRef} className="flex-1 min-h-0 p-1" />
    </div>
  );
}
