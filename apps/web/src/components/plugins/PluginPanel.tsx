'use client';

import { useState, useCallback } from 'react';
import {
  Puzzle, Play, RefreshCw, Plus, ChevronDown, ChevronRight, CheckCircle,
} from 'lucide-react';

interface PluginTool {
  name: string;
  description: string;
  inputSchema?: Record<string, unknown>;
}

interface Plugin {
  name: string;
  description: string;
  version: string;
  tools: PluginTool[];
}

interface McpTool {
  name: string;
  description: string;
  inputSchema?: Record<string, unknown>;
  plugin?: string;
}

interface ToolResult {
  success: boolean;
  output?: string;
  error?: string;
}

const API = 'http://localhost:8001/api/plugins';

export default function PluginPanel() {
  const [plugins, setPlugins] = useState<Plugin[]>([]);
  const [mcpTools, setMcpTools] = useState<McpTool[]>([]);
  const [expandedPlugin, setExpandedPlugin] = useState<string | null>(null);
  const [activeTool, setActiveTool] = useState<{ plugin: string; tool: string } | null>(null);
  const [toolInputs, setToolInputs] = useState<Record<string, string>>({});
  const [toolResult, setToolResult] = useState<ToolResult | null>(null);
  const [regName, setRegName] = useState('');
  const [regDesc, setRegDesc] = useState('');
  const [showRegister, setShowRegister] = useState(false);
  const [showMcp, setShowMcp] = useState(false);
  const [loading, setLoading] = useState('');
  const [error, setError] = useState('');

  const apiCall = useCallback(async (path: string, method = 'GET', body?: unknown) => {
    setLoading(path);
    setError('');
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

  const loadPlugins = useCallback(async () => {
    const data = await apiCall('');
    setPlugins(data.plugins || data || []);
  }, [apiCall]);

  const loadMcp = useCallback(async () => {
    const data = await apiCall('/mcp');
    setMcpTools(data.tools || data || []);
  }, [apiCall]);

  const handleReload = useCallback(async () => {
    await apiCall('/reload', 'POST');
    await loadPlugins();
  }, [apiCall, loadPlugins]);

  const handleRegister = useCallback(async () => {
    if (!regName.trim()) return;
    await apiCall('', 'POST', { name: regName, description: regDesc });
    setRegName('');
    setRegDesc('');
    setShowRegister(false);
    await loadPlugins();
  }, [apiCall, regName, regDesc, loadPlugins]);

  const handleExecute = useCallback(async (pluginName: string, toolName: string) => {
    const inputs: Record<string, unknown> = {};
    for (const [k, v] of Object.entries(toolInputs)) {
      if (v) inputs[k] = v;
    }
    const data = await apiCall(`/${pluginName}/tools/${toolName}`, 'POST', { inputs });
    setToolResult(data);
  }, [apiCall, toolInputs]);

  const isLoading = (key: string) => loading !== '' && loading === key;

  return (
    <div className="flex flex-col h-full bg-slate-900/50">
      {/* Header */}
      <div className="flex items-center justify-between px-3 py-2 border-b border-slate-700/50">
        <div className="flex items-center gap-2">
          <Puzzle className="w-3.5 h-3.5 text-purple-400 shrink-0" />
          <span className="text-xs text-slate-400 font-medium">Plugins</span>
          <span className="text-[10px] px-1.5 py-0.5 rounded bg-purple-400/10 text-purple-300 border border-purple-400/20">
            {plugins.length}
          </span>
        </div>
        <div className="flex items-center gap-1">
          <button
            onClick={() => { setShowMcp(!showMcp); if (!showMcp && !mcpTools.length) loadMcp(); }}
            className={`p-1 rounded text-xs transition-colors ${showMcp ? 'text-purple-400 bg-purple-400/10' : 'text-slate-500 hover:text-slate-300 hover:bg-slate-800'}`}
            title="MCP tools view"
          >
            {showMcp ? <ChevronDown className="w-3 h-3" /> : <ChevronRight className="w-3 h-3" />}
          </button>
          <button
            onClick={handleReload}
            disabled={isLoading('/reload')}
            className="p-1 rounded text-slate-500 hover:text-slate-300 hover:bg-slate-800 transition-colors disabled:opacity-50"
            title="Reload plugins"
          >
            <RefreshCw className={`w-3 h-3 ${isLoading('/reload') ? 'animate-spin' : ''}`} />
          </button>
          <button
            onClick={() => setShowRegister(!showRegister)}
            className={`p-1 rounded transition-colors ${showRegister ? 'text-purple-400 bg-purple-400/10' : 'text-slate-500 hover:text-slate-300 hover:bg-slate-800'}`}
            title="Register plugin"
          >
            <Plus className="w-3 h-3" />
          </button>
        </div>
      </div>

      {/* Content */}
      <div className="flex-1 overflow-y-auto p-3 space-y-3">
        {/* Error */}
        {error && (
          <div className="bg-red-900/30 border border-red-700/30 rounded-lg px-3 py-2 text-xs text-red-300">
            {error}
            <button onClick={() => setError('')} className="ml-2 text-red-400 hover:text-red-300">×</button>
          </div>
        )}

        {/* Register form */}
        {showRegister && (
          <div className="bg-slate-800/60 border border-slate-700/50 rounded-lg p-3 space-y-2">
            <div className="text-[10px] uppercase tracking-wider text-slate-500 font-medium">Register Plugin</div>
            <input
              value={regName}
              onChange={(e) => setRegName(e.target.value)}
              placeholder="Plugin name..."
              className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-purple-500/50 focus:ring-1 focus:ring-purple-500/20 transition-colors"
            />
            <input
              value={regDesc}
              onChange={(e) => setRegDesc(e.target.value)}
              placeholder="Description..."
              className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-2.5 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-purple-500/50 focus:ring-1 focus:ring-purple-500/20 transition-colors"
            />
            <button
              onClick={handleRegister}
              disabled={!regName.trim() || isLoading('')}
              className="bg-purple-600 hover:bg-purple-500 disabled:opacity-50 text-white text-xs px-3 py-1.5 rounded-lg transition-colors"
            >
              Register
            </button>
          </div>
        )}

        {/* MCP tools view */}
        {showMcp && (
          <div className="space-y-1">
            <div className="text-[10px] uppercase tracking-wider text-slate-500 font-medium">MCP Tools</div>
            <div className="bg-slate-800/60 border border-slate-700/50 rounded-lg p-2 max-h-64 overflow-y-auto space-y-1.5">
              {isLoading('/mcp') && <div className="text-[10px] text-slate-500 italic">Loading...</div>}
              {mcpTools.map((t) => (
                <div key={t.name} className="border-b border-slate-700/30 pb-1.5 last:border-0 last:pb-0">
                  <div className="text-xs text-purple-300 font-mono">{t.name}</div>
                  <div className="text-[10px] text-slate-400">{t.description}</div>
                  {t.plugin && <div className="text-[9px] text-slate-600">from: {t.plugin}</div>}
                </div>
              ))}
              {!isLoading('/mcp') && mcpTools.length === 0 && (
                <div className="text-[10px] text-slate-500 italic">No MCP tools</div>
              )}
            </div>
          </div>
        )}

        {/* Plugin list */}
        <div className="space-y-1">
          <div className="text-[10px] uppercase tracking-wider text-slate-500 font-medium">Installed</div>
          <button
            onClick={loadPlugins}
            disabled={isLoading('')}
            className="text-[10px] text-purple-400 hover:text-purple-300 transition-colors"
          >
            {plugins.length === 0 ? 'Load plugins' : 'Refresh'}
          </button>
          {plugins.map((p) => (
            <div key={p.name} className="bg-slate-800/60 border border-slate-700/50 rounded-lg">
              <button
                onClick={() => setExpandedPlugin(expandedPlugin === p.name ? null : p.name)}
                className="w-full flex items-center gap-2 px-2.5 py-2 text-left hover:bg-slate-700/30 transition-colors rounded-lg"
              >
                {expandedPlugin === p.name ? (
                  <ChevronDown className="w-3 h-3 text-slate-400 shrink-0" />
                ) : (
                  <ChevronRight className="w-3 h-3 text-slate-400 shrink-0" />
                )}
                <Puzzle className="w-3 h-3 text-purple-400 shrink-0" />
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-1.5">
                    <span className="text-xs text-white font-medium truncate">{p.name}</span>
                    <span className="text-[9px] text-slate-500">v{p.version}</span>
                  </div>
                  <div className="text-[10px] text-slate-400 truncate">{p.description}</div>
                </div>
                <span className="text-[9px] text-slate-500 shrink-0">{p.tools?.length || 0} tools</span>
              </button>

              {expandedPlugin === p.name && (
                <div className="border-t border-slate-700/30 px-2.5 py-2 space-y-2">
                  {p.tools?.map((t) => (
                    <div key={t.name}>
                      <button
                        onClick={() => {
                          if (activeTool?.plugin === p.name && activeTool?.tool === t.name) {
                            setActiveTool(null);
                          } else {
                            setActiveTool({ plugin: p.name, tool: t.name });
                            setToolInputs({});
                            setToolResult(null);
                          }
                        }}
                        className={`w-full flex items-center gap-2 px-2 py-1.5 rounded text-left transition-colors ${
                          activeTool?.plugin === p.name && activeTool?.tool === t.name
                            ? 'bg-purple-600/20 border border-purple-500/30'
                            : 'hover:bg-slate-700/30'
                        }`}
                      >
                        <Play className="w-2.5 h-2.5 text-purple-400 shrink-0" />
                        <div className="flex-1 min-w-0">
                          <div className="text-[11px] text-purple-300 font-mono">{t.name}</div>
                          <div className="text-[10px] text-slate-500 truncate">{t.description}</div>
                        </div>
                      </button>

                      {activeTool?.plugin === p.name && activeTool?.tool === t.name && (
                        <div className="mt-2 ml-4 space-y-2">
                          {t.inputSchema?.properties && Object.keys(t.inputSchema.properties as Record<string, unknown>).length > 0 ? (
                            <div className="space-y-1.5">
                              {(Object.entries(t.inputSchema.properties as Record<string, { type?: string; description?: string }>)).map(([key, schema]) => (
                                <div key={key}>
                                  <label className="text-[9px] text-slate-500 block mb-0.5">{key}{schema.description ? ` — ${schema.description}` : ''}</label>
                                  <input
                                    value={toolInputs[key] || ''}
                                    onChange={(e) => setToolInputs({ ...toolInputs, [key]: e.target.value })}
                                    placeholder={schema.type || 'text'}
                                    className="w-full bg-slate-800/50 border border-slate-700 rounded px-2 py-1 text-[11px] text-white placeholder-slate-600 focus:outline-none focus:border-purple-500/50 transition-colors"
                                  />
                                </div>
                              ))}
                            </div>
                          ) : (
                            <div className="text-[10px] text-slate-600 italic">No inputs required</div>
                          )}
                          <button
                            onClick={() => handleExecute(p.name, t.name)}
                            disabled={isLoading(`/${p.name}/tools/${t.name}`)}
                            className="bg-purple-600 hover:bg-purple-500 disabled:opacity-50 text-white text-[11px] px-2.5 py-1 rounded-lg transition-colors flex items-center gap-1"
                          >
                            <Play className="w-2.5 h-2.5" />
                            Execute
                          </button>
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>

        {/* Tool result */}
        {toolResult && (
          <div className="space-y-1">
            <div className="text-[10px] uppercase tracking-wider text-slate-500 font-medium">Result</div>
            <div className={`bg-slate-800/60 border rounded-lg p-2 ${toolResult.success ? 'border-green-700/30' : 'border-red-700/30'}`}>
              <div className="flex items-center gap-1.5 mb-1">
                {toolResult.success ? (
                  <CheckCircle className="w-3 h-3 text-green-400" />
                ) : (
                  <span className="text-red-400 text-xs">!</span>
                )}
                <span className={`text-[10px] font-medium ${toolResult.success ? 'text-green-300' : 'text-red-300'}`}>
                  {toolResult.success ? 'Success' : 'Error'}
                </span>
              </div>
              <pre className="text-[10px] font-mono text-slate-300 whitespace-pre-wrap break-all">
                {toolResult.output || toolResult.error || 'No output'}
              </pre>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
