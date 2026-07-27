'use client';

import { useState, useRef, useEffect, useCallback } from 'react';
import {
  Send, Bot, User, Sparkles, Loader2, Wifi, WifiOff, FileCode,
  CheckCircle, Brain, Clock, ChevronDown, RotateCcw, AlertCircle,
  GitBranch, Play, Shield, Rocket, ArrowRight, Check, X as XIcon,
} from 'lucide-react';

interface Message {
  role: 'user' | 'assistant';
  content: string;
  agent?: string;
  color?: string;
  timestamp: Date;
  streaming?: boolean;
  type?: string;
  score?: number;
  issues?: string[];
}

const WORKFLOW_PHASES = [
  { id: 'pm', name: 'Product Manager', icon: '📋', color: '#a855f7' },
  { id: 'architect', name: 'Architect', icon: '🏗️', color: '#8b5cf6' },
  { id: 'developer', name: 'Developer', icon: '💻', color: '#22c55e' },
  { id: 'tester', name: 'Tester', icon: '🧪', color: '#eab308' },
  { id: 'reviewer', name: 'Reviewer', icon: '🔍', color: '#ef4444' },
  { id: 'devops', name: 'DevOps', icon: '🚀', color: '#06b6d4' },
];

const WS_URL = 'ws://localhost:8001/ws/chat';

export default function ChatPanel({
  onFileUpdate,
  onSessionUpdate,
  onWorkflowUpdate,
}: {
  onFileUpdate?: (path: string, content: string) => void;
  onSessionUpdate?: (sessionId: string) => void;
  onWorkflowUpdate?: (status: any) => void;
}) {
  const [messages, setMessages] = useState<Message[]>([
    {
      role: 'assistant',
      content:
        "Welcome to ForgeKit v2.0. Describe what you want to build and I'll guide you through the full development workflow:\n\n1. Product Manager creates PRD/SRS\n2. You approve\n3. Architect designs the system\n4. Developer writes the code\n5. Tester runs tests\n6. Reviewer checks quality\n7. DevOps sets up deployment\n\nOr use /commands for direct agent access.",
      agent: 'ForgeKit',
      color: '#3b82f6',
      timestamp: new Date(),
    },
  ]);
  const [input, setInput] = useState('');
  const [isThinking, setIsThinking] = useState(false);
  const [connected, setConnected] = useState(false);
  const [awaitingApproval, setAwaitingApproval] = useState(false);
  const [workflowPhase, setWorkflowPhase] = useState<string>('');
  const wsRef = useRef<WebSocket | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const thinkingTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const onFileUpdateRef = useRef(onFileUpdate);
  const onSessionUpdateRef = useRef(onSessionUpdate);
  const onWorkflowUpdateRef = useRef(onWorkflowUpdate);
  onFileUpdateRef.current = onFileUpdate;
  onSessionUpdateRef.current = onSessionUpdate;
  onWorkflowUpdateRef.current = onWorkflowUpdate;

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;
    const ws = new WebSocket(WS_URL);

    ws.onopen = () => setConnected(true);
    ws.onclose = () => {
      setConnected(false);
      setTimeout(connect, 3000);
    };
    ws.onerror = () => setConnected(false);

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);

      switch (data.type) {
        case 'session':
          setMessages([{
            role: 'assistant',
            content: data.content,
            agent: 'ForgeKit',
            color: '#3b82f6',
            timestamp: new Date(),
            type: 'session',
          }]);
          onSessionUpdateRef.current?.(data.session_id);
          break;

        case 'user_message':
          setMessages((prev) => [...prev, {
            role: 'user', content: data.content, agent: 'You', timestamp: new Date(),
          }]);
          break;

        case 'thinking':
          setMessages((prev) => [...prev, {
            role: 'assistant', content: data.content, agent: data.agent,
            timestamp: new Date(), streaming: true,
          }]);
          break;

        case 'agent_start':
          setWorkflowPhase(data.agent);
          setMessages((prev) => {
            const updated = [...prev];
            const last = updated[updated.length - 1];
            if (last?.streaming) {
              updated[updated.length - 1] = {
                ...last, agent: data.name, color: data.color, content: '',
              };
            }
            return updated;
          });
          break;

        case 'token':
          setMessages((prev) => {
            const updated = [...prev];
            const idx = updated.findIndex((m) => m.streaming && m.agent !== 'System');
            if (idx >= 0) {
              updated[idx] = { ...updated[idx], content: updated[idx].content + data.content };
            } else {
              updated.push({
                role: 'assistant', content: data.content, agent: data.agent,
                timestamp: new Date(), streaming: true,
              });
            }
            return updated;
          });
          break;

        case 'agent_end':
          setMessages((prev) => {
            const updated = [...prev];
            const idx = updated.findIndex((m) => m.streaming);
            if (idx >= 0) {
              updated[idx] = { ...updated[idx], content: data.content, streaming: false };
            } else {
              updated.push({
                role: 'assistant', content: data.content, agent: data.agent,
                timestamp: new Date(),
              });
            }
            return updated;
          });
          clearThinkingTimeout();
          setIsThinking(false);
          break;

        case 'plan_ready':
        case 'workflow_awaiting_approval':
          setAwaitingApproval(true);
          setMessages((prev) => [...prev, {
            role: 'assistant',
            content: data.content,
            agent: 'Product Manager',
            color: '#a855f7',
            timestamp: new Date(),
            type: 'approval_needed',
          }]);
          clearThinkingTimeout();
          setIsThinking(false);
          break;

        case 'workflow_start':
        case 'workflow_approved':
        case 'workflow_changes':
          setWorkflowPhase(data.phase || 'architect');
          setMessages((prev) => [...prev, {
            role: 'assistant',
            content: data.content,
            agent: 'ForgeKit',
            color: '#3b82f6',
            timestamp: new Date(),
            type: 'workflow',
          }]);
          break;

        case 'workflow_complete':
          setWorkflowPhase('complete');
          setMessages((prev) => [...prev, {
            role: 'assistant',
            content: data.content,
            agent: 'ForgeKit',
            color: '#22c55e',
            timestamp: new Date(),
            type: 'workflow',
          }]);
          clearThinkingTimeout();
          setIsThinking(false);
          break;

        case 'files_written':
          setMessages((prev) => [...prev, {
            role: 'assistant',
            content: `Files written: ${(data.results as any[]).map((r: any) => r.path || r.action).join(', ')}`,
            agent: data.agent,
            color: '#22c55e',
            timestamp: new Date(),
            type: 'files_written',
          }]);
          break;

        case 'file_update':
          onFileUpdateRef.current?.(data.path, data.content);
          break;

        case 'review_complete':
          setMessages((prev) => [...prev, {
            role: 'assistant',
            content: `Code Review Score: ${data.score}/10`,
            agent: 'Reviewer',
            color: data.score >= 7 ? '#22c55e' : '#ef4444',
            timestamp: new Date(),
            type: 'review',
            score: data.score,
            issues: data.issues,
          }]);
          break;

        case 'error':
          setMessages((prev) => [...prev, {
            role: 'assistant', content: `Error: ${data.content}`,
            agent: data.agent || 'System', timestamp: new Date(), type: 'error',
          }]);
          clearThinkingTimeout();
          setIsThinking(false);
          break;

        case 'message':
          setMessages((prev) => [...prev, {
            role: 'assistant', content: data.content, agent: data.agent,
            color: data.color, timestamp: new Date(),
          }]);
          clearThinkingTimeout();
          setIsThinking(false);
          break;
      }
    };

    wsRef.current = ws;
  }, []);

  useEffect(() => {
    connect();
    return () => { wsRef.current?.close(); };
  }, [connect]);

  const clearThinkingTimeout = () => {
    if (thinkingTimeoutRef.current) {
      clearTimeout(thinkingTimeoutRef.current);
      thinkingTimeoutRef.current = null;
    }
  };

  const handleSend = () => {
    if (!input.trim() || isThinking) return;

    const text = input.trim();
    setIsThinking(true);
    if (thinkingTimeoutRef.current) clearTimeout(thinkingTimeoutRef.current);
    thinkingTimeoutRef.current = setTimeout(() => setIsThinking(false), 120000);

    wsRef.current?.send(JSON.stringify({ content: text, action: 'chat' }));
    setInput('');
  };

  const handleApproval = (approved: boolean) => {
    setAwaitingApproval(false);
    setIsThinking(true);
    const text = approved ? 'yes, approved, lets build it' : 'no, here are my changes: ' + input;
    wsRef.current?.send(JSON.stringify({ content: text, action: 'chat' }));
    setInput('');
  };

  const handleReset = () => {
    wsRef.current?.send(JSON.stringify({ action: 'reset' }));
    setIsThinking(false);
    setAwaitingApproval(false);
    setWorkflowPhase('');
    setMessages([]);
  };

  const getAgentIcon = (agent: string, type?: string) => {
    if (type === 'files_written') return <CheckCircle className="w-3.5 h-3.5 text-green-400" />;
    if (type === 'approval_needed') return <ArrowRight className="w-3.5 h-3.5 text-purple-400" />;
    if (type === 'workflow') return <Play className="w-3.5 h-3.5 text-blue-400" />;
    if (type === 'review') return <Shield className="w-3.5 h-3.5 text-red-400" />;
    if (type === 'error') return <AlertCircle className="w-3.5 h-3.5 text-red-400" />;
    if (type === 'session') return <Clock className="w-3.5 h-3.5 text-slate-400" />;
    if (type === 'memory') return <Brain className="w-3.5 h-3.5 text-cyan-400" />;
    return <Bot className="w-3.5 h-3.5" style={{ color: '#60a5fa' }} />;
  };

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center px-3 py-2 border-b border-slate-800 gap-2">
        <Sparkles className="w-3.5 h-3.5 text-blue-400 shrink-0" />
        <span className="text-xs text-slate-400 font-medium shrink-0">Chat</span>
        <div className="ml-auto flex items-center gap-1.5">
          <button onClick={handleReset} className="p-1 rounded text-slate-500 hover:text-slate-300 hover:bg-slate-800 transition-colors" title="Reset">
            <RotateCcw className="w-3 h-3" />
          </button>
          {connected ? (
            <Wifi className="w-3 h-3 text-green-400" />
          ) : (
            <WifiOff className="w-3 h-3 text-red-400" />
          )}
        </div>
      </div>

      {/* Workflow Pipeline */}
      {workflowPhase && workflowPhase !== 'idle' && workflowPhase !== 'complete' && (
        <div className="px-3 py-2 border-b border-slate-800 bg-slate-900/50">
          <div className="flex items-center gap-1">
            {WORKFLOW_PHASES.map((phase, i) => {
              const isCurrent = workflowPhase === phase.id;
              const isPast = WORKFLOW_PHASES.findIndex(p => p.id === workflowPhase) > i;
              return (
                <div key={phase.id} className="flex items-center">
                  <div
                    className={`w-6 h-6 rounded-full flex items-center justify-center text-[10px] transition-all ${
                      isCurrent ? 'ring-2 ring-offset-1 ring-offset-[#0d1117]' : ''
                    } ${isPast ? 'bg-slate-700 text-white' : isCurrent ? 'bg-slate-600 text-white' : 'bg-slate-800 text-slate-500'}`}
                    style={isCurrent ? { backgroundColor: phase.color + '30', color: phase.color, boxShadow: `0 0 0 2px ${phase.color}40` } : {}}
                    title={phase.name}
                  >
                    {isPast ? <Check className="w-3 h-3" /> : i + 1}
                  </div>
                  {i < WORKFLOW_PHASES.length - 1 && (
                    <div className={`w-4 h-px ${isPast ? 'bg-slate-500' : 'bg-slate-800'}`} />
                  )}
                </div>
              );
            })}
          </div>
          <div className="text-[10px] text-slate-500 mt-1">
            {WORKFLOW_PHASES.find(p => p.id === workflowPhase)?.name || workflowPhase}
          </div>
        </div>
      )}

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {messages.map((msg, i) => (
          <div key={i} className={`flex gap-2 ${msg.role === 'user' ? 'justify-end' : ''}`}>
            {msg.role === 'assistant' && (
              <div
                className="w-6 h-6 rounded-md border flex items-center justify-center shrink-0 mt-0.5"
                style={{
                  backgroundColor: msg.color ? `${msg.color}20` : '#1e40af20',
                  borderColor: msg.color ? `${msg.color}40` : '#2563eb40',
                }}
              >
                {getAgentIcon(msg.agent || '', msg.type)}
              </div>
            )}
            <div
              className={`max-w-[85%] px-3 py-2 rounded-lg text-sm leading-relaxed ${
                msg.role === 'user'
                  ? 'bg-blue-600 text-white rounded-br-sm'
                  : msg.type === 'error'
                  ? 'bg-red-900/30 text-red-300 border border-red-700/30 rounded-bl-sm'
                  : msg.type === 'session'
                  ? 'bg-slate-800/40 text-slate-400 border border-slate-700/30 rounded-bl-sm text-xs'
                  : 'bg-slate-800/80 text-slate-200 border border-slate-700/50 rounded-bl-sm'
              }`}
            >
              {msg.agent && (
                <div className="text-[10px] font-medium mb-1 uppercase tracking-wider" style={{ color: msg.color || '#60a5fa' }}>
                  {msg.agent}
                  {msg.streaming && (
                    <span className="ml-1.5 inline-flex items-center gap-0.5">
                      <span className="inline-block w-1 h-1 rounded-full bg-current animate-bounce" style={{ animationDelay: '0ms' }} />
                      <span className="inline-block w-1 h-1 rounded-full bg-current animate-bounce" style={{ animationDelay: '150ms' }} />
                      <span className="inline-block w-1 h-1 rounded-full bg-current animate-bounce" style={{ animationDelay: '300ms' }} />
                    </span>
                  )}
                </div>
              )}
              <div className="whitespace-pre-wrap">{msg.content}</div>
              {msg.type === 'review' && msg.score !== undefined && (
                <div className={`mt-2 px-2 py-1 rounded text-xs ${msg.score >= 7 ? 'bg-green-900/30 text-green-400' : 'bg-red-900/30 text-red-400'}`}>
                  Score: {msg.score}/10
                </div>
              )}
            </div>
            {msg.role === 'user' && (
              <div className="w-6 h-6 rounded-md bg-slate-700 flex items-center justify-center shrink-0 mt-0.5">
                <User className="w-3.5 h-3.5 text-slate-300" />
              </div>
            )}
          </div>
        ))}

        {isThinking && !messages.some((m) => m.streaming) && (
          <div className="flex gap-2">
            <div className="w-6 h-6 rounded-md bg-blue-600/20 border border-blue-600/30 flex items-center justify-center shrink-0">
              <Loader2 className="w-3.5 h-3.5 text-blue-400 animate-spin" />
            </div>
            <div className="bg-slate-800/80 border border-slate-700/50 rounded-lg rounded-bl-sm px-3 py-2 text-sm text-slate-400 flex items-center gap-2">
              <span className="inline-flex gap-0.5">
                <span className="w-1.5 h-1.5 rounded-full bg-slate-500 animate-bounce" style={{ animationDelay: '0ms' }} />
                <span className="w-1.5 h-1.5 rounded-full bg-slate-500 animate-bounce" style={{ animationDelay: '150ms' }} />
                <span className="w-1.5 h-1.5 rounded-full bg-slate-500 animate-bounce" style={{ animationDelay: '300ms' }} />
              </span>
              Thinking...
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Approval buttons */}
      {awaitingApproval && (
        <div className="px-3 py-2 border-t border-slate-800 bg-slate-900/50">
          <div className="text-[10px] text-slate-400 mb-1.5">Review the PRD/SRS above:</div>
          <div className="flex gap-2">
            <button
              onClick={() => handleApproval(true)}
              className="flex-1 flex items-center justify-center gap-1.5 px-3 py-2 bg-green-600 hover:bg-green-500 text-white text-xs font-medium rounded-lg transition-colors"
            >
              <Check className="w-3.5 h-3.5" />
              Approve & Build
            </button>
            <button
              onClick={() => handleApproval(false)}
              className="flex-1 flex items-center justify-center gap-1.5 px-3 py-2 bg-slate-700 hover:bg-slate-600 text-white text-xs font-medium rounded-lg transition-colors"
            >
              <XIcon className="w-3.5 h-3.5" />
              Request Changes
            </button>
          </div>
        </div>
      )}

      {/* Input */}
      <div className="p-3 border-t border-slate-800">
        <div className="flex gap-2">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                handleSend();
              }
            }}
            placeholder={
              connected
                ? awaitingApproval
                  ? 'Describe changes or approve above...'
                  : 'Describe what you want to build...'
                : 'Connecting...'
            }
            className="flex-1 bg-slate-800/50 border border-slate-700 rounded-lg px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-blue-500/50 focus:ring-1 focus:ring-blue-500/20 transition-colors"
            disabled={isThinking || !connected}
          />
          <button
            onClick={handleSend}
            disabled={!input.trim() || isThinking || !connected}
            className="bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:hover:bg-blue-600 rounded-lg px-3 py-2 transition-colors"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
        <div className="flex items-center gap-3 mt-1.5 text-[10px] text-slate-500">
          <span>Enter to send</span>
          <span>/help for commands</span>
        </div>
      </div>
    </div>
  );
}
