'use client';

import { useState, useCallback } from 'react';
import { Play, Loader2, Terminal, AlertCircle } from 'lucide-react';

interface SandboxResponse {
  output: string;
  exit_code: number;
}

const LANGUAGES = [
  { id: 'python', label: 'Python', extension: '.py' },
  { id: 'javascript', label: 'JavaScript', extension: '.js' },
];

const DEFAULT_CODE: Record<string, string> = {
  python: 'print("Hello, World!")',
  javascript: 'console.log("Hello, World!");',
};

export default function SandboxPanel() {
  const [language, setLanguage] = useState('python');
  const [code, setCode] = useState(DEFAULT_CODE.python);
  const [output, setOutput] = useState('');
  const [exitCode, setExitCode] = useState<number | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleLanguageChange = useCallback((lang: string) => {
    setLanguage(lang);
    setCode(DEFAULT_CODE[lang] || '');
    setOutput('');
    setExitCode(null);
    setError('');
  }, []);

  const handleRun = useCallback(async () => {
    if (!code.trim()) return;
    setLoading(true);
    setOutput('');
    setExitCode(null);
    setError('');

    try {
      const res = await fetch('http://localhost:8001/api/sandbox/run', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ language, code }),
      });

      if (!res.ok) {
        throw new Error(`Server responded with ${res.status}`);
      }

      const data: SandboxResponse = await res.json();
      setOutput(data.output);
      setExitCode(data.exit_code);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to execute code');
    } finally {
      setLoading(false);
    }
  }, [language, code]);

  const currentLang = LANGUAGES.find((l) => l.id === language) || LANGUAGES[0];

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center px-3 py-2 border-b border-slate-800 gap-2">
        <Terminal className="w-3.5 h-3.5 text-green-400 shrink-0" />
        <span className="text-xs text-slate-400 font-medium shrink-0">Code Sandbox</span>

        <div className="ml-auto flex items-center gap-1.5">
          {/* Language Selector */}
          <select
            value={language}
            onChange={(e) => handleLanguageChange(e.target.value)}
            className="bg-slate-800/50 border border-slate-700 rounded px-2 py-0.5 text-[10px] text-slate-300 focus:outline-none focus:border-blue-500/50 cursor-pointer"
          >
            {LANGUAGES.map((lang) => (
              <option key={lang.id} value={lang.id}>
                {lang.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Code Editor */}
      <div className="p-3 border-b border-slate-800">
        <textarea
          value={code}
          onChange={(e) => setCode(e.target.value)}
          spellCheck={false}
          className="w-full h-48 bg-slate-900/80 border border-slate-700/50 rounded-lg p-3 font-mono text-xs text-slate-200 placeholder-slate-600 focus:outline-none focus:border-blue-500/50 focus:ring-1 focus:ring-blue-500/20 resize-none transition-colors"
          placeholder={`Write your ${currentLang.label} code here...`}
        />
        <div className="mt-2 flex items-center gap-2">
          <button
            onClick={handleRun}
            disabled={loading || !code.trim()}
            className="flex items-center gap-1.5 bg-green-600 hover:bg-green-500 disabled:opacity-50 disabled:hover:bg-green-600 text-white rounded-lg px-3 py-1.5 text-xs font-medium transition-colors"
          >
            {loading ? (
              <Loader2 className="w-3 h-3 animate-spin" />
            ) : (
              <Play className="w-3 h-3" />
            )}
            {loading ? 'Running...' : 'Run'}
          </button>

          {exitCode !== null && (
            <span
              className={`text-[10px] font-mono px-1.5 py-0.5 rounded ${
                exitCode === 0
                  ? 'bg-green-900/30 text-green-400 border border-green-700/30'
                  : 'bg-red-900/30 text-red-400 border border-red-700/30'
              }`}
            >
              exit: {exitCode}
            </span>
          )}
        </div>
      </div>

      {/* Output */}
      <div className="flex-1 overflow-y-auto p-3">
        <div className="flex items-center gap-1.5 mb-2">
          <Terminal className="w-3 h-3 text-slate-500" />
          <span className="text-[10px] text-slate-500 font-medium uppercase tracking-wider">Output</span>
        </div>

        {error && (
          <div className="flex items-start gap-2 bg-red-900/30 border border-red-700/30 rounded-lg p-3 text-xs text-red-300">
            <AlertCircle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
            <span className="whitespace-pre-wrap">{error}</span>
          </div>
        )}

        {!error && !output && !loading && (
          <div className="text-xs text-slate-600 italic">
            Run your code to see output here.
          </div>
        )}

        {loading && !output && (
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Loader2 className="w-3 h-3 animate-spin" />
            Executing...
          </div>
        )}

        {output && (
          <pre className="bg-slate-900/80 border border-slate-700/50 rounded-lg p-3 font-mono text-xs text-slate-200 whitespace-pre-wrap overflow-x-auto">
            {output}
          </pre>
        )}
      </div>
    </div>
  );
}
