'use client';

import { useState, useCallback, useEffect } from 'react';
import { FolderOpen, Plus, Loader2, RefreshCw, ArrowLeft } from 'lucide-react';

interface Project {
  id: string;
  name: string;
  description: string;
  created_at: string;
}

const API_BASE = 'http://localhost:8001/api';

export default function ProjectsPanel() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(false);
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [creating, setCreating] = useState(false);
  const [selected, setSelected] = useState<Project | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  const fetchProjects = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/projects`);
      const data = await res.json();
      setProjects(Array.isArray(data) ? data : data.projects || []);
    } catch {
      // silently fail
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    fetchProjects();
  }, [fetchProjects]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    setCreating(true);
    try {
      await fetch(`${API_BASE}/projects`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, description }),
      });
      setName('');
      setDescription('');
      fetchProjects();
    } catch {
      // silently fail
    }
    setCreating(false);
  };

  const handleSelect = async (project: Project) => {
    setDetailLoading(true);
    try {
      const res = await fetch(`${API_BASE}/projects/${project.id}`);
      const data = await res.json();
      setSelected(data);
    } catch {
      setSelected(project);
    }
    setDetailLoading(false);
  };

  if (selected) {
    return (
      <div className="flex flex-col h-full">
        <div className="flex items-center px-3 py-2 border-b border-slate-800 gap-2">
          <button
            onClick={() => setSelected(null)}
            className="p-1 rounded text-slate-500 hover:text-slate-300 hover:bg-slate-800 transition-colors"
          >
            <ArrowLeft className="w-3 h-3" />
          </button>
          <FolderOpen className="w-3.5 h-3.5 text-yellow-400 shrink-0" />
          <span className="text-xs text-slate-200 font-medium shrink-0">{selected.name}</span>
        </div>

        <div className="flex-1 overflow-y-auto p-3 space-y-3">
          {detailLoading ? (
            <div className="flex items-center justify-center p-6">
              <Loader2 className="w-4 h-4 text-slate-500 animate-spin" />
            </div>
          ) : (
            <>
              {selected.description && (
                <div className="bg-slate-800/40 border border-slate-700/30 rounded-lg p-3">
                  <div className="text-[10px] text-slate-500 uppercase tracking-wider mb-1">Description</div>
                  <div className="text-xs text-slate-300 leading-relaxed">{selected.description}</div>
                </div>
              )}

              <div className="bg-slate-800/40 border border-slate-700/30 rounded-lg p-3">
                <div className="text-[10px] text-slate-500 uppercase tracking-wider mb-1">Created</div>
                <div className="text-xs text-slate-300">
                  {new Date(selected.created_at).toLocaleString()}
                </div>
              </div>

              <div className="bg-slate-800/40 border border-slate-700/30 rounded-lg p-3">
                <div className="text-[10px] text-slate-500 uppercase tracking-wider mb-1">Project ID</div>
                <div className="text-[10px] text-slate-400 font-mono">{selected.id}</div>
              </div>
            </>
          )}
        </div>
      </div>
    );
  }

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center px-3 py-2 border-b border-slate-800 gap-2">
        <FolderOpen className="w-3.5 h-3.5 text-yellow-400 shrink-0" />
        <span className="text-xs text-slate-400 font-medium shrink-0">Projects</span>
        <button
          onClick={fetchProjects}
          className="ml-auto p-1 rounded text-slate-500 hover:text-slate-300 hover:bg-slate-800 transition-colors"
          title="Refresh"
        >
          <RefreshCw className="w-3 h-3" />
        </button>
      </div>

      <form onSubmit={handleCreate} className="p-3 border-b border-slate-800 space-y-2">
        <input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Project name"
          className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500/50 transition-colors"
        />
        <div className="flex gap-2">
          <input
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Description"
            className="flex-1 bg-slate-800/50 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500/50 transition-colors"
          />
          <button
            type="submit"
            disabled={creating || !name.trim()}
            className="bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:hover:bg-blue-600 rounded-lg px-3 py-1.5 text-xs text-white transition-colors flex items-center gap-1"
          >
            {creating ? <Loader2 className="w-3 h-3 animate-spin" /> : <Plus className="w-3 h-3" />}
            Add
          </button>
        </div>
      </form>

      <div className="flex-1 overflow-y-auto">
        {loading && projects.length === 0 ? (
          <div className="flex items-center justify-center p-6">
            <Loader2 className="w-4 h-4 text-slate-500 animate-spin" />
          </div>
        ) : projects.length === 0 ? (
          <div className="p-6 text-center text-xs text-slate-500">No projects yet</div>
        ) : (
          <div className="divide-y divide-slate-800">
            {projects.map((project) => (
              <button
                key={project.id}
                onClick={() => handleSelect(project)}
                className="w-full text-left px-3 py-2 hover:bg-slate-800/50 transition-colors"
              >
                <div className="text-xs text-slate-200 font-medium">{project.name}</div>
                {project.description && (
                  <div className="text-[10px] text-slate-500 mt-0.5 truncate">{project.description}</div>
                )}
                <div className="text-[10px] text-slate-600 mt-0.5">
                  {new Date(project.created_at).toLocaleDateString()}
                </div>
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
