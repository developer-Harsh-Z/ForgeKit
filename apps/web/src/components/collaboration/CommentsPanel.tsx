'use client';

import { useState, useCallback, useEffect } from 'react';
import { MessageSquare, Plus, Loader2, RefreshCw, Check } from 'lucide-react';

interface Comment {
  id: string;
  file_path: string;
  line_number: number;
  content: string;
  resolved: boolean;
}

const API_BASE = 'http://localhost:8001/api';

export default function CommentsPanel() {
  const [comments, setComments] = useState<Comment[]>([]);
  const [loading, setLoading] = useState(false);
  const [filePath, setFilePath] = useState('');
  const [lineNumber, setLineNumber] = useState('');
  const [content, setContent] = useState('');
  const [creating, setCreating] = useState(false);
  const [fileFilter, setFileFilter] = useState('');

  const fetchComments = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/comments`);
      const data = await res.json();
      setComments(Array.isArray(data) ? data : data.comments || []);
    } catch {
      // silently fail
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    fetchComments();
  }, [fetchComments]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!filePath.trim() || !content.trim() || !lineNumber.trim()) return;
    setCreating(true);
    try {
      await fetch(`${API_BASE}/comments`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          file_path: filePath,
          line_number: parseInt(lineNumber, 10),
          content,
        }),
      });
      setFilePath('');
      setLineNumber('');
      setContent('');
      fetchComments();
    } catch {
      // silently fail
    }
    setCreating(false);
  };

  const handleResolve = async (id: string) => {
    try {
      await fetch(`${API_BASE}/comments/${id}/resolve`, { method: 'PUT' });
      fetchComments();
    } catch {
      // silently fail
    }
  };

  const filtered = fileFilter
    ? comments.filter((c) => c.file_path.includes(fileFilter))
    : comments;

  const uniqueFiles = [...new Set(comments.map((c) => c.file_path))];

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center px-3 py-2 border-b border-slate-800 gap-2">
        <MessageSquare className="w-3.5 h-3.5 text-cyan-400 shrink-0" />
        <span className="text-xs text-slate-400 font-medium shrink-0">Comments</span>
        <button
          onClick={fetchComments}
          className="ml-auto p-1 rounded text-slate-500 hover:text-slate-300 hover:bg-slate-800 transition-colors"
          title="Refresh"
        >
          <RefreshCw className="w-3 h-3" />
        </button>
      </div>

      <form onSubmit={handleCreate} className="p-3 border-b border-slate-800 space-y-2">
        <div className="flex gap-2">
          <input
            value={filePath}
            onChange={(e) => setFilePath(e.target.value)}
            placeholder="File path"
            className="flex-1 bg-slate-800/50 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500/50 transition-colors"
          />
          <input
            value={lineNumber}
            onChange={(e) => setLineNumber(e.target.value)}
            placeholder="Line"
            type="number"
            min="1"
            className="w-16 bg-slate-800/50 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500/50 transition-colors"
          />
        </div>
        <div className="flex gap-2">
          <input
            value={content}
            onChange={(e) => setContent(e.target.value)}
            placeholder="Comment content"
            className="flex-1 bg-slate-800/50 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500/50 transition-colors"
          />
          <button
            type="submit"
            disabled={creating || !filePath.trim() || !content.trim() || !lineNumber.trim()}
            className="bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:hover:bg-blue-600 rounded-lg px-3 py-1.5 text-xs text-white transition-colors flex items-center gap-1"
          >
            {creating ? <Loader2 className="w-3 h-3 animate-spin" /> : <Plus className="w-3 h-3" />}
            Add
          </button>
        </div>
      </form>

      {uniqueFiles.length > 0 && (
        <div className="px-3 py-1.5 border-b border-slate-800 flex gap-1.5 overflow-x-auto">
          <button
            onClick={() => setFileFilter('')}
            className={`text-[10px] px-1.5 py-0.5 rounded border whitespace-nowrap transition-colors ${
              !fileFilter
                ? 'bg-blue-600/20 text-blue-400 border-blue-500/30'
                : 'text-slate-500 border-slate-700 hover:text-slate-300'
            }`}
          >
            All
          </button>
          {uniqueFiles.map((f) => (
            <button
              key={f}
              onClick={() => setFileFilter(f)}
              className={`text-[10px] px-1.5 py-0.5 rounded border whitespace-nowrap transition-colors ${
                fileFilter === f
                  ? 'bg-blue-600/20 text-blue-400 border-blue-500/30'
                  : 'text-slate-500 border-slate-700 hover:text-slate-300'
              }`}
            >
              {f.split('/').pop()}
            </button>
          ))}
        </div>
      )}

      <div className="flex-1 overflow-y-auto">
        {loading && comments.length === 0 ? (
          <div className="flex items-center justify-center p-6">
            <Loader2 className="w-4 h-4 text-slate-500 animate-spin" />
          </div>
        ) : filtered.length === 0 ? (
          <div className="p-6 text-center text-xs text-slate-500">
            {comments.length === 0 ? 'No comments yet' : 'No comments match filter'}
          </div>
        ) : (
          <div className="divide-y divide-slate-800">
            {filtered.map((comment) => (
              <div
                key={comment.id}
                className={`px-3 py-2 hover:bg-slate-800/50 transition-colors ${
                  comment.resolved ? 'opacity-50' : ''
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5 min-w-0">
                    <span className="text-[10px] text-slate-500 font-mono shrink-0">
                      {comment.file_path.split('/').pop()}:{comment.line_number}
                    </span>
                  </div>
                  {!comment.resolved && (
                    <button
                      onClick={() => handleResolve(comment.id)}
                      className="p-0.5 rounded text-slate-600 hover:text-green-400 hover:bg-green-500/10 transition-colors shrink-0"
                      title="Resolve"
                    >
                      <Check className="w-3 h-3" />
                    </button>
                  )}
                </div>
                <div
                  className={`text-xs mt-1 leading-relaxed ${
                    comment.resolved
                      ? 'text-slate-500 line-through'
                      : 'text-slate-300'
                  }`}
                >
                  {comment.content}
                </div>
                <div className="text-[10px] text-slate-600 mt-0.5 truncate">{comment.file_path}</div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
