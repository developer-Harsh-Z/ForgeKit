'use client';

import { useState, useEffect } from 'react';
import { X, Key, Check, AlertCircle, Loader2, Eye, EyeOff } from 'lucide-react';

const API = 'http://localhost:8001';

interface ProviderConfig {
  id: string;
  name: string;
  placeholder: string;
  color: string;
  docs: string;
}

const PROVIDERS: ProviderConfig[] = [
  { id: 'openai', name: 'OpenAI', placeholder: 'sk-...', color: '#10a37f', docs: 'https://platform.openai.com/api-keys' },
  { id: 'anthropic', name: 'Anthropic', placeholder: 'sk-ant-...', color: '#d4a574', docs: 'https://console.anthropic.com/settings/keys' },
  { id: 'google', name: 'Google Gemini', placeholder: 'AIza...', color: '#4285f4', docs: 'https://aistudio.google.com/app/apikey' },
];

export default function SettingsPanel({ onClose }: { onClose: () => void }) {
  const [keys, setKeys] = useState<Record<string, string>>({});
  const [newKeys, setNewKeys] = useState<Record<string, string>>({});
  const [testing, setTesting] = useState<string | null>(null);
  const [testResult, setTestResult] = useState<{ provider: string; success: boolean; message: string } | null>(null);
  const [showKey, setShowKey] = useState<Record<string, boolean>>({});
  const [status, setStatus] = useState<any>(null);

  useEffect(() => {
    fetch(`${API}/api/keys`)
      .then((r) => r.json())
      .then((data) => setKeys(data.keys || {}))
      .catch(() => {});

    fetch(`${API}/api/health`)
      .then((r) => r.json())
      .then((data) => setStatus(data.llm))
      .catch(() => {});
  }, []);

  const handleSave = async (provider: string) => {
    const apiKey = newKeys[provider];
    if (!apiKey) return;

    try {
      const res = await fetch(`${API}/api/keys`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider, api_key: apiKey }),
      });
      const data = await res.json();
      if (data.success) {
        setKeys((prev) => ({ ...prev, [provider]: apiKey.slice(0, 8) + '...' }));
        setNewKeys((prev) => ({ ...prev, [provider]: '' }));
        setStatus(data.status);
      }
    } catch (err) {
      console.error('Failed to save key:', err);
    }
  };

  const handleTest = async (provider: string) => {
    const apiKey = newKeys[provider] || '';
    if (!apiKey) return;
    setTesting(provider);
    setTestResult(null);

    try {
      const res = await fetch(`${API}/api/keys/test`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider, api_key: apiKey }),
      });
      const data = await res.json();
      setTestResult({ provider, success: data.success, message: data.response || data.error || 'Unknown' });
    } catch (err) {
      setTestResult({ provider, success: false, message: 'Connection failed' });
    }
    setTesting(null);
  };

  const handleRemove = async (provider: string) => {
    try {
      await fetch(`${API}/api/keys/${provider}`, { method: 'DELETE' });
      setKeys((prev) => {
        const next = { ...prev };
        delete next[provider];
        return next;
      });
      setStatus((prev: any) => ({ ...prev, [provider]: { available: false, configured: false } }));
    } catch (err) {
      console.error('Failed to remove key:', err);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm" onClick={onClose}>
      <div
        className="bg-[#0d1117] border border-slate-700 rounded-xl shadow-2xl w-full max-w-lg max-h-[80vh] overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between px-5 py-4 border-b border-slate-800">
          <div className="flex items-center gap-2">
            <Key className="w-4 h-4 text-blue-400" />
            <h2 className="text-sm font-semibold">Settings — API Keys</h2>
          </div>
          <button onClick={onClose} className="p-1 rounded text-slate-400 hover:text-white hover:bg-slate-800 transition-colors">
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="p-5 overflow-y-auto max-h-[calc(80vh-64px)] space-y-4">
          {/* Active provider */}
          {status?.active_provider && (
            <div className="px-3 py-2 bg-green-900/20 border border-green-700/30 rounded-lg text-xs text-green-400">
              Active provider: <span className="font-medium">{status.active_provider}</span>
            </div>
          )}

          {/* Provider configs */}
          {PROVIDERS.map((provider) => {
            const hasKey = !!keys[provider.id];
            const isConfigured = status?.[provider.id]?.configured;
            return (
              <div key={provider.id} className="border border-slate-800 rounded-lg p-3">
                <div className="flex items-center justify-between mb-2">
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 rounded-full" style={{ backgroundColor: provider.color }} />
                    <span className="text-sm font-medium">{provider.name}</span>
                    {isConfigured && (
                      <span className="text-[10px] px-1.5 py-0.5 bg-green-900/30 text-green-400 rounded">Configured</span>
                    )}
                  </div>
                  {hasKey && (
                    <button onClick={() => handleRemove(provider.id)} className="text-[10px] text-red-400 hover:text-red-300 transition-colors">
                      Remove
                    </button>
                  )}
                </div>

                {hasKey ? (
                  <div className="text-xs text-slate-400">
                    Key: {keys[provider.id]}
                  </div>
                ) : (
                  <div className="space-y-2">
                    <div className="flex gap-2">
                      <input
                        type={showKey[provider.id] ? 'text' : 'password'}
                        value={newKeys[provider.id] || ''}
                        onChange={(e) => setNewKeys((prev) => ({ ...prev, [provider.id]: e.target.value }))}
                        placeholder={provider.placeholder}
                        className="flex-1 bg-slate-800/50 border border-slate-700 rounded px-2 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500/50 font-mono"
                      />
                      <button
                        onClick={() => setShowKey((prev) => ({ ...prev, [provider.id]: !prev[provider.id] }))}
                        className="p-1.5 rounded text-slate-500 hover:bg-slate-800 transition-colors"
                      >
                        {showKey[provider.id] ? <EyeOff className="w-3 h-3" /> : <Eye className="w-3 h-3" />}
                      </button>
                    </div>
                    <div className="flex gap-2">
                      <button
                        onClick={() => handleSave(provider.id)}
                        disabled={!newKeys[provider.id]}
                        className="flex-1 px-3 py-1.5 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 text-white text-xs rounded transition-colors"
                      >
                        Save
                      </button>
                      <button
                        onClick={() => handleTest(provider.id)}
                        disabled={!newKeys[provider.id] || testing === provider.id}
                        className="px-3 py-1.5 bg-slate-700 hover:bg-slate-600 disabled:opacity-50 text-white text-xs rounded transition-colors"
                      >
                        {testing === provider.id ? <Loader2 className="w-3 h-3 animate-spin" /> : 'Test'}
                      </button>
                    </div>
                    <a href={provider.docs} target="_blank" rel="noopener noreferrer" className="text-[10px] text-slate-500 hover:text-slate-400 transition-colors">
                      Get API key →
                    </a>
                  </div>
                )}

                {testResult?.provider === provider.id && (
                  <div className={`mt-2 px-2 py-1 rounded text-xs flex items-center gap-1 ${testResult.success ? 'bg-green-900/30 text-green-400' : 'bg-red-900/30 text-red-400'}`}>
                    {testResult.success ? <Check className="w-3 h-3" /> : <AlertCircle className="w-3 h-3" />}
                    {testResult.message}
                  </div>
                )}
              </div>
            );
          })}

          {/* Free providers info */}
          <div className="border border-slate-800 rounded-lg p-3">
            <div className="flex items-center gap-2 mb-2">
              <div className="w-2 h-2 rounded-full bg-slate-500" />
              <span className="text-sm font-medium">Free Providers</span>
            </div>
            <div className="space-y-1 text-xs text-slate-400">
              <div className="flex items-center gap-2">
                <div className={`w-1.5 h-1.5 rounded-full ${status?.ollama?.available ? 'bg-green-500' : 'bg-red-500'}`} />
                Ollama (local) — {status?.ollama?.available ? 'Online' : 'Offline'}
              </div>
              <div className="flex items-center gap-2">
                <div className={`w-1.5 h-1.5 rounded-full ${status?.freellmapi?.available ? 'bg-green-500' : 'bg-red-500'}`} />
                FreeLLM API — {status?.freellmapi?.available ? 'Online' : 'Offline'}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
