'use client';

import { useState, useCallback } from 'react';
import {
  Globe, Camera, Play, Loader2, CheckCircle, XCircle,
} from 'lucide-react';

interface CheckResult {
  type: string;
  value: string;
  passed: boolean;
  message?: string;
}

interface ScreenshotResponse {
  image: string;
}

interface TestResponse {
  results: CheckResult[];
}

interface LogsResponse {
  logs: string[];
}

export default function BrowserPanel() {
  const [url, setUrl] = useState('http://localhost:3000');
  const [screenshot, setScreenshot] = useState('');
  const [checks, setChecks] = useState('[{"type":"url_contains","value":"/"}]');
  const [testResults, setTestResults] = useState<CheckResult[]>([]);
  const [logs, setLogs] = useState<string[]>([]);
  const [screenshotLoading, setScreenshotLoading] = useState(false);
  const [testLoading, setTestLoading] = useState(false);
  const [logsLoading, setLogsLoading] = useState(false);
  const [error, setError] = useState('');

  const handleScreenshot = useCallback(async () => {
    if (!url.trim()) return;
    setScreenshotLoading(true);
    setScreenshot('');
    setError('');

    try {
      const res = await fetch('http://localhost:8001/api/browser/screenshot', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url }),
      });

      if (!res.ok) throw new Error(`Server responded with ${res.status}`);
      const data: ScreenshotResponse = await res.json();
      setScreenshot(data.image);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to take screenshot');
    } finally {
      setScreenshotLoading(false);
    }
  }, [url]);

  const handleTest = useCallback(async () => {
    if (!url.trim()) return;
    setTestLoading(true);
    setTestResults([]);
    setError('');

    try {
      const parsedChecks = JSON.parse(checks);
      const res = await fetch('http://localhost:8001/api/browser/test', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url, checks: parsedChecks }),
      });

      if (!res.ok) throw new Error(`Server responded with ${res.status}`);
      const data: TestResponse = await res.json();
      setTestResults(data.results);
    } catch (err) {
      if (err instanceof SyntaxError) {
        setError('Invalid JSON in checks input');
      } else {
        setError(err instanceof Error ? err.message : 'Failed to run tests');
      }
    } finally {
      setTestLoading(false);
    }
  }, [url, checks]);

  const handleLogs = useCallback(async () => {
    if (!url.trim()) return;
    setLogsLoading(true);
    setLogs([]);
    setError('');

    try {
      const res = await fetch('http://localhost:8001/api/browser/logs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ url }),
      });

      if (!res.ok) throw new Error(`Server responded with ${res.status}`);
      const data: LogsResponse = await res.json();
      setLogs(data.logs);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch logs');
    } finally {
      setLogsLoading(false);
    }
  }, [url]);

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center px-3 py-2 border-b border-slate-800 gap-2">
        <Globe className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
        <span className="text-xs text-slate-400 font-medium shrink-0">Browser Testing</span>
      </div>

      {/* URL Input */}
      <div className="p-3 border-b border-slate-800">
        <div className="flex gap-2">
          <input
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="http://localhost:3000"
            className="flex-1 bg-slate-800/50 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500/50 focus:ring-1 focus:ring-blue-500/20 transition-colors"
          />
          <button
            onClick={handleScreenshot}
            disabled={screenshotLoading || !url.trim()}
            className="flex items-center gap-1.5 bg-cyan-600 hover:bg-cyan-500 disabled:opacity-50 disabled:hover:bg-cyan-600 text-white rounded-lg px-3 py-1.5 text-xs font-medium transition-colors"
          >
            {screenshotLoading ? (
              <Loader2 className="w-3 h-3 animate-spin" />
            ) : (
              <Camera className="w-3 h-3" />
            )}
            Screenshot
          </button>
        </div>
      </div>

      {/* Screenshot Display */}
      {screenshot && (
        <div className="p-3 border-b border-slate-800">
          <div className="text-[10px] text-slate-500 font-medium uppercase tracking-wider mb-2">Screenshot</div>
          <div className="border border-slate-700/50 rounded-lg overflow-hidden bg-slate-900/80">
            <img
              src={`data:image/png;base64,${screenshot}`}
              alt="Browser screenshot"
              className="w-full h-auto"
            />
          </div>
        </div>
      )}

      {/* Test Configuration */}
      <div className="p-3 border-b border-slate-800">
        <div className="text-[10px] text-slate-500 font-medium uppercase tracking-wider mb-2">Checks (JSON)</div>
        <textarea
          value={checks}
          onChange={(e) => setChecks(e.target.value)}
          spellCheck={false}
          className="w-full h-20 bg-slate-900/80 border border-slate-700/50 rounded-lg p-2 font-mono text-[10px] text-slate-200 placeholder-slate-600 focus:outline-none focus:border-blue-500/50 focus:ring-1 focus:ring-blue-500/20 resize-none transition-colors"
          placeholder='[{"type":"url_contains","value":"/"}]'
        />
        <div className="mt-2 flex items-center gap-2">
          <button
            onClick={handleTest}
            disabled={testLoading || !url.trim()}
            className="flex items-center gap-1.5 bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:hover:bg-blue-600 text-white rounded-lg px-3 py-1.5 text-xs font-medium transition-colors"
          >
            {testLoading ? (
              <Loader2 className="w-3 h-3 animate-spin" />
            ) : (
              <Play className="w-3 h-3" />
            )}
            {testLoading ? 'Testing...' : 'Test'}
          </button>

          <button
            onClick={handleLogs}
            disabled={logsLoading || !url.trim()}
            className="flex items-center gap-1.5 bg-slate-700 hover:bg-slate-600 disabled:opacity-50 disabled:hover:bg-slate-700 text-slate-300 rounded-lg px-3 py-1.5 text-xs font-medium transition-colors"
          >
            {logsLoading ? (
              <Loader2 className="w-3 h-3 animate-spin" />
            ) : (
              <Globe className="w-3 h-3" />
            )}
            Console Logs
          </button>
        </div>
      </div>

      {/* Results Area */}
      <div className="flex-1 overflow-y-auto p-3">
        {error && (
          <div className="flex items-start gap-2 bg-red-900/30 border border-red-700/30 rounded-lg p-3 text-xs text-red-300 mb-3">
            <XCircle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
            <span className="whitespace-pre-wrap">{error}</span>
          </div>
        )}

        {/* Test Results */}
        {testResults.length > 0 && (
          <div className="mb-3">
            <div className="flex items-center gap-1.5 mb-2">
              <span className="text-[10px] text-slate-500 font-medium uppercase tracking-wider">Test Results</span>
              <span
                className={`text-[10px] font-mono px-1.5 py-0.5 rounded ${
                  testResults.every((r) => r.passed)
                    ? 'bg-green-900/30 text-green-400 border border-green-700/30'
                    : 'bg-red-900/30 text-red-400 border border-red-700/30'
                }`}
              >
                {testResults.filter((r) => r.passed).length}/{testResults.length} passed
              </span>
            </div>
            <div className="space-y-1">
              {testResults.map((result, i) => (
                <div
                  key={i}
                  className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs border ${
                    result.passed
                      ? 'bg-green-900/20 border-green-700/30 text-green-300'
                      : 'bg-red-900/20 border-red-700/30 text-red-300'
                  }`}
                >
                  {result.passed ? (
                    <CheckCircle className="w-3 h-3 shrink-0 text-green-400" />
                  ) : (
                    <XCircle className="w-3 h-3 shrink-0 text-red-400" />
                  )}
                  <span className="font-mono text-[10px] text-slate-500 shrink-0">{result.type}</span>
                  <span className="font-mono text-[10px] text-slate-400 truncate">{result.value}</span>
                  {result.message && (
                    <span className="ml-auto text-[10px] text-slate-500 truncate">{result.message}</span>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Console Logs */}
        {logs.length > 0 && (
          <div>
            <div className="flex items-center gap-1.5 mb-2">
              <span className="text-[10px] text-slate-500 font-medium uppercase tracking-wider">Console Logs</span>
              <span className="text-[10px] font-mono text-slate-600">({logs.length})</span>
            </div>
            <pre className="bg-slate-900/80 border border-slate-700/50 rounded-lg p-3 font-mono text-[10px] text-slate-200 whitespace-pre-wrap overflow-x-auto">
              {logs.join('\n')}
            </pre>
          </div>
        )}

        {!error && !testResults.length && !logs.length && !screenshotLoading && !testLoading && !logsLoading && (
          <div className="text-xs text-slate-600 italic">
            Enter a URL and use the buttons above to test your application.
          </div>
        )}

        {(screenshotLoading || testLoading || logsLoading) && (
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Loader2 className="w-3 h-3 animate-spin" />
            Working...
          </div>
        )}
      </div>
    </div>
  );
}
