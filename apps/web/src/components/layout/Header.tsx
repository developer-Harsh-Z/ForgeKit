'use client';

import { Hammer, Settings, GitBranch, Cpu, Brain, Database } from 'lucide-react';

interface HeaderProps {
  llmStatus?: any;
  memoryCount?: number;
  sessionId?: string;
  workflowStatus?: any;
  onSettings?: () => void;
}

export default function Header({ llmStatus, memoryCount, sessionId, workflowStatus, onSettings }: HeaderProps) {
  const activeProvider = llmStatus?.active_provider || 'offline';
  const providerLabel = activeProvider.charAt(0).toUpperCase() + activeProvider.slice(1);
  const isOnline = activeProvider !== 'offline';
  const llmDot = isOnline ? 'bg-green-500' : 'bg-red-500';
  const llmColor = isOnline ? 'text-green-400' : 'text-red-400';

  const phase = workflowStatus?.phase || 'idle';
  const phaseLabel = phase === 'idle' ? '' : phase.charAt(0).toUpperCase() + phase.slice(1);

  return (
    <header className="h-10 border-b border-slate-800 bg-[#0d1117] flex items-center px-3 gap-3 shrink-0">
      <div className="flex items-center gap-2">
        <div className="w-5 h-5 rounded bg-blue-600 flex items-center justify-center">
          <Hammer className="w-3 h-3 text-white" />
        </div>
        <span className="font-bold text-xs tracking-tight">ForgeKit</span>
        <span className="text-[10px] text-slate-500">v2.0</span>
      </div>

      <div className="flex-1" />

      {/* Workflow phase */}
      {phaseLabel && phase !== 'idle' && phase !== 'complete' && (
        <>
          <div className="flex items-center gap-1.5 px-2 py-0.5 bg-purple-900/20 border border-purple-700/30 rounded text-[10px] text-purple-400">
            <span className="w-1.5 h-1.5 rounded-full bg-purple-500 animate-pulse" />
            {phaseLabel}
          </div>
          <div className="w-px h-3 bg-slate-700" />
        </>
      )}

      <div className="flex items-center gap-3 text-[10px]">
        <div className="flex items-center gap-1.5" title="LLM Provider">
          <div className={`w-1.5 h-1.5 rounded-full ${llmDot}`} />
          <Cpu className={`w-3 h-3 ${llmColor}`} />
          <span className={llmColor}>{providerLabel}</span>
        </div>

        <div className="w-px h-3 bg-slate-700" />

        <div className="flex items-center gap-1.5" title="Memory entries">
          <Brain className="w-3 h-3 text-purple-400" />
          <span className="text-purple-400">{memoryCount ?? 0}</span>
        </div>

        {sessionId && (
          <>
            <div className="w-px h-3 bg-slate-700" />
            <div className="flex items-center gap-1.5" title="Session">
              <Database className="w-3 h-3 text-slate-500" />
              <span className="text-slate-500 font-mono">{sessionId.slice(0, 8)}</span>
            </div>
          </>
        )}
      </div>

      <div className="flex items-center gap-2 ml-2">
        <button
          onClick={onSettings}
          className="p-1.5 rounded text-slate-400 hover:bg-slate-800 hover:text-slate-200 transition-colors"
          title="Settings"
        >
          <Settings className="w-3.5 h-3.5" />
        </button>
      </div>
    </header>
  );
}
