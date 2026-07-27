'use client';

import { useState, useCallback, useEffect } from 'react';
import {
  GitBranch, GitCommit, GitPullRequest, GitMerge,
  RefreshCw, Plus, Minus, ChevronDown, ChevronRight,
} from 'lucide-react';

interface GitStatus {
  branch: string;
  modified: string[];
  staged: string[];
  untracked: string[];
}

interface GitCommitEntry {
  hash: string;
  message: string;
  author: string;
  date: string;
}

const API = 'http://localhost:8001/api/git';

export default function GitPanel() {
  const [status, setStatus] = useState<GitStatus | null>(null);
  const [commits, setCommits] = useState<GitCommitEntry[]>([]);
  const [diff, setDiff] = useState('');
  const [commitMsg, setCommitMsg] = useState('');
  const [branchName, setBranchName] = useState('');
  const [loading, setLoading] = useState('');
  const [error, setError] = useState('');
  const [logOpen, setLogOpen] = useState(false);
  const [diffOpen, setDiffOpen] = useState(false);
  const [isRepo, setIsRepo] = useState(true);

  const clearError = () => setError('');

  const apiCall = useCallback(async (path: string, method = 'GET', body?: unknown) => {
    setLoading(path);
    clearError();
    try {
      const res = await fetch(`${API}${path}`, {
        method,
        headers: body ? { 'Content-Type': 'application/json' } : undefined,
        body: body ? JSON.stringify(body) : undefined,
      });
      if (!res.ok) {
        const data = await res.json().catch(() => ({}));
        throw new Error(data.detail || `HTTP ${res.status}`);
      }
      return await res.json();
    } catch (e: unknown) {
      const msg = e instanceof Error ? e.message : String(e);
      setError(msg);
      throw e;
    } finally {
      setLoading('');
    }
  }, []);

  const loadStatus = useCallback(async () => {
    try {
      const data = await apiCall('/status');
      setStatus(data);
      setIsRepo(true);
    } catch {
      setIsRepo(false);
    }
  }, [apiCall]);

  useEffect(() => { loadStatus(); }, [loadStatus]);

  const handleInit = useCallback(async () => {
    await apiCall('/init', 'POST');
    await loadStatus();
  }, [apiCall, loadStatus]);

  const handleCommit = useCallback(async () => {
    if (!commitMsg.trim()) return;
    await apiCall('/commit', 'POST', { message: commitMsg });
    setCommitMsg('');
    await loadStatus();
  }, [apiCall, commitMsg, loadStatus]);

  const handleBranch = useCallback(async () => {
    if (!branchName.trim()) return;
    await apiCall('/branch', 'POST', { name: branchName });
    setBranchName('');
    await loadStatus();
  }, [apiCall, branchName, loadStatus]);

  const handlePush = useCallback(async () => {
    await apiCall('/push', 'POST');
  }, [apiCall]);

  const handlePull = useCallback(async () => {
    await apiCall('/pull', 'POST');
    await loadStatus();
  }, [apiCall, loadStatus]);

  const loadLog = useCallback(async () => {
    const data = await apiCall('/log');
    setCommits(data.commits || data || []);
  }, [apiCall]);

  const loadDiff = useCallback(async () => {
    const data = await apiCall('/diff');
    setDiff(data.diff || data || '');
  }, [apiCall]);

  const isLoading = (key: string) => loading === key;

  return (
    <div className="flex flex-col h-full bg-slate-900/50">
      {/* Header */}
      <div className="flex items-center justify-between px-3 py-2 border-b border-slate-700/50">
        <div className="flex items-center gap-2">
          <GitBranch className="w-3.5 h-3.5 text-orange-400 shrink-0" />
          <span className="text-xs text-slate-400 font-medium">Git</span>
          {status?.branch && (
            <span className="text-[10px] px-1.5 py-0.5 rounded bg-orange-400/10 text-orange-300 border border-orange-400/20">
              {status.branch}
            </span>
          )}
        </div>
        <button
          onClick={loadStatus}
          disabled={isLoading('/status')}
          className="p-1 rounded text-slate-500 hover:text-slate-300 hover:bg-slate-800 transition-colors disabled:opacity-50"
          title="Refresh status"
        >
          <RefreshCw className={`w-3 h-3 ${isLoading('/status') ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {/* Not a repo */}
        {!isRepo && (
          <div className="bg-slate-800/60 border border-slate-700/50 rounded-lg p-4 text-center space-y-3">
            <p className="text-xs text-slate-400">Not a git repository</p>
            <button
              onClick={handleInit}
              disabled={isLoading('/init')}
              className="bg-orange-600 hover:bg-orange-500 disabled:opacity-50 text-white text-xs px-3 py-1.5 rounded-lg transition-colors flex items-center gap-1.5 mx-auto"
            >
              <Plus className="w-3 h-3" />
              Initialize Repository
            </button>
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="bg-red-900/30 border border-red-700/30 rounded-lg px-3 py-2 text-xs text-red-300">
            {error}
            <button onClick={clearError} className="ml-2 text-red-400 hover:text-red-300">×</button>
          </div>
        )}

        {/* Status section */}
        {status && (
          <div className="space-y-2">
            <div className="text-[10px] uppercase tracking-wider text-slate-500 font-medium">Status</div>
            <div className="bg-slate-800/60 border border-slate-700/50 rounded-lg p-2 space-y-1.5">
              <div className="flex items-center gap-2 text-xs">
                <GitBranch className="w-3 h-3 text-slate-400" />
                <span className="text-slate-300">{status.branch}</span>
              </div>
              {(status.modified?.length || 0) > 0 && (
                <div className="space-y-0.5">
                  {status.modified.map((f) => (
                    <div key={f} className="flex items-center gap-1.5 text-xs text-amber-300">
                      <Minus className="w-2.5 h-2.5" />
                      <span className="truncate">{f}</span>
                    </div>
                  ))}
                </div>
              )}
              {(status.staged?.length || 0) > 0 && (
                <div className="space-y-0.5">
                  {status.staged.map((f) => (
                    <div key={f} className="flex items-center gap-1.5 text-xs text-green-300">
                      <Plus className="w-2.5 h-2.5" />
                      <span className="truncate">{f}</span>
                    </div>
                  ))}
                </div>
              )}
              {(status.untracked?.length || 0) > 0 && (
                <div className="space-y-0.5">
                  {status.untracked.map((f) => (
                    <div key={f} className="flex items-center gap-1.5 text-xs text-slate-400">
                      <span>?</span>
                      <span className="truncate">{f}</span>
                    </div>
                  ))}
                </div>
              )}
              {!status.modified?.length && !status.staged?.length && !status.untracked?.length && (
                <div className="text-[10px] text-slate-500 italic">Clean working tree</div>
              )}
            </div>
          </div>
        )}

        {/* Commit section */}
        {isRepo && (
          <div className="space-y-2">
            <div className="text-[10px] uppercase tracking-wider text-slate-500 font-medium">Commit</div>
            <div className="flex gap-2">
              <input
                value={commitMsg}
                onChange={(e) => setCommitMsg(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleCommit()}
                placeholder="Commit message..."
                className="flex-1 bg-slate-800/50 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-orange-500/50 focus:ring-1 focus:ring-orange-500/20 transition-colors"
              />
              <button
                onClick={handleCommit}
                disabled={!commitMsg.trim() || isLoading('/commit')}
                className="bg-orange-600 hover:bg-orange-500 disabled:opacity-50 disabled:hover:bg-orange-600 text-white text-xs px-2.5 py-1.5 rounded-lg transition-colors flex items-center gap-1"
              >
                <GitCommit className="w-3 h-3" />
                Commit
              </button>
            </div>
          </div>
        )}

        {/* Branch section */}
        {isRepo && (
          <div className="space-y-2">
            <div className="text-[10px] uppercase tracking-wider text-slate-500 font-medium">Branch</div>
            <div className="flex gap-2">
              <input
                value={branchName}
                onChange={(e) => setBranchName(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && handleBranch()}
                placeholder="New branch name..."
                className="flex-1 bg-slate-800/50 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-orange-500/50 focus:ring-1 focus:ring-orange-500/20 transition-colors"
              />
              <button
                onClick={handleBranch}
                disabled={!branchName.trim() || isLoading('/branch')}
                className="bg-slate-700 hover:bg-slate-600 disabled:opacity-50 text-slate-300 text-xs px-2.5 py-1.5 rounded-lg transition-colors flex items-center gap-1"
              >
                <GitBranch className="w-3 h-3" />
                Create Branch
              </button>
            </div>
          </div>
        )}

        {/* Remote section */}
        {isRepo && (
          <div className="space-y-2">
            <div className="text-[10px] uppercase tracking-wider text-slate-500 font-medium">Remote</div>
            <div className="flex gap-2">
              <button
                onClick={handlePush}
                disabled={isLoading('/push')}
                className="flex-1 bg-slate-700 hover:bg-slate-600 disabled:opacity-50 text-slate-300 text-xs px-2.5 py-1.5 rounded-lg transition-colors flex items-center justify-center gap-1"
              >
                <GitPullRequest className="w-3 h-3" />
                Push
              </button>
              <button
                onClick={handlePull}
                disabled={isLoading('/pull')}
                className="flex-1 bg-slate-700 hover:bg-slate-600 disabled:opacity-50 text-slate-300 text-xs px-2.5 py-1.5 rounded-lg transition-colors flex items-center justify-center gap-1"
              >
                <GitMerge className="w-3 h-3" />
                Pull
              </button>
            </div>
          </div>
        )}

        {/* Log section */}
        {isRepo && (
          <div className="space-y-1">
            <button
              onClick={() => { setLogOpen(!logOpen); if (!logOpen && !commits.length) loadLog(); }}
              className="flex items-center gap-1.5 text-[10px] uppercase tracking-wider text-slate-500 font-medium hover:text-slate-400 transition-colors"
            >
              {logOpen ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
              Log
            </button>
            {logOpen && (
              <div className="bg-slate-800/60 border border-slate-700/50 rounded-lg p-2 max-h-48 overflow-y-auto space-y-1.5">
                {isLoading('/log') && <div className="text-[10px] text-slate-500 italic">Loading...</div>}
                {commits.map((c) => (
                  <div key={c.hash} className="border-b border-slate-700/30 pb-1.5 last:border-0 last:pb-0">
                    <div className="flex items-center gap-1.5">
                      <GitCommit className="w-2.5 h-2.5 text-orange-400/70 shrink-0" />
                      <span className="text-[10px] font-mono text-orange-300">{c.hash?.slice(0, 7)}</span>
                      <span className="text-[10px] text-slate-400 truncate">{c.message}</span>
                    </div>
                    <div className="text-[9px] text-slate-600 ml-4">{c.author} · {c.date}</div>
                  </div>
                ))}
                {!isLoading('/log') && commits.length === 0 && (
                  <div className="text-[10px] text-slate-500 italic">No commits</div>
                )}
              </div>
            )}
          </div>
        )}

        {/* Diff section */}
        {isRepo && (
          <div className="space-y-1">
            <button
              onClick={() => { setDiffOpen(!diffOpen); if (!diffOpen && !diff) loadDiff(); }}
              className="flex items-center gap-1.5 text-[10px] uppercase tracking-wider text-slate-500 font-medium hover:text-slate-400 transition-colors"
            >
              {diffOpen ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
              Diff
            </button>
            {diffOpen && (
              <div className="bg-slate-800/60 border border-slate-700/50 rounded-lg p-2 max-h-48 overflow-y-auto">
                {isLoading('/diff') && <div className="text-[10px] text-slate-500 italic">Loading...</div>}
                {diff && (
                  <pre className="text-[10px] font-mono text-slate-300 whitespace-pre-wrap leading-relaxed">{diff}</pre>
                )}
                {!isLoading('/diff') && !diff && (
                  <div className="text-[10px] text-slate-500 italic">No changes</div>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
