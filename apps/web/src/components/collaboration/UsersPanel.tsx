'use client';

import { useState, useCallback, useEffect } from 'react';
import { Users, Plus, Loader2, RefreshCw } from 'lucide-react';

interface User {
  id: string;
  username: string;
  email: string;
  role: string;
  created_at: string;
}

const API_BASE = 'http://localhost:8001/api';

const ROLE_COLORS: Record<string, string> = {
  admin: 'bg-red-500/20 text-red-400 border-red-500/30',
  developer: 'bg-green-500/20 text-green-400 border-green-500/30',
  viewer: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
};

export default function UsersPanel() {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(false);
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [role, setRole] = useState('viewer');
  const [creating, setCreating] = useState(false);

  const fetchUsers = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/users`);
      const data = await res.json();
      setUsers(Array.isArray(data) ? data : data.users || []);
    } catch {
      // silently fail
    }
    setLoading(false);
  }, []);

  useEffect(() => {
    fetchUsers();
  }, [fetchUsers]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!username.trim() || !email.trim()) return;
    setCreating(true);
    try {
      await fetch(`${API_BASE}/users`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ username, email, role }),
      });
      setUsername('');
      setEmail('');
      setRole('viewer');
      fetchUsers();
    } catch {
      // silently fail
    }
    setCreating(false);
  };

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center px-3 py-2 border-b border-slate-800 gap-2">
        <Users className="w-3.5 h-3.5 text-purple-400 shrink-0" />
        <span className="text-xs text-slate-400 font-medium shrink-0">Users</span>
        <button
          onClick={fetchUsers}
          className="ml-auto p-1 rounded text-slate-500 hover:text-slate-300 hover:bg-slate-800 transition-colors"
          title="Refresh"
        >
          <RefreshCw className="w-3 h-3" />
        </button>
      </div>

      <form onSubmit={handleCreate} className="p-3 border-b border-slate-800 space-y-2">
        <input
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          placeholder="Username"
          className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500/50 transition-colors"
        />
        <input
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="Email"
          type="email"
          className="w-full bg-slate-800/50 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-blue-500/50 transition-colors"
        />
        <div className="flex gap-2">
          <select
            value={role}
            onChange={(e) => setRole(e.target.value)}
            className="flex-1 bg-slate-800/50 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-white focus:outline-none focus:border-blue-500/50 transition-colors"
          >
            <option value="admin">Admin</option>
            <option value="developer">Developer</option>
            <option value="viewer">Viewer</option>
          </select>
          <button
            type="submit"
            disabled={creating || !username.trim() || !email.trim()}
            className="bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:hover:bg-blue-600 rounded-lg px-3 py-1.5 text-xs text-white transition-colors flex items-center gap-1"
          >
            {creating ? <Loader2 className="w-3 h-3 animate-spin" /> : <Plus className="w-3 h-3" />}
            Add
          </button>
        </div>
      </form>

      <div className="flex-1 overflow-y-auto">
        {loading && users.length === 0 ? (
          <div className="flex items-center justify-center p-6">
            <Loader2 className="w-4 h-4 text-slate-500 animate-spin" />
          </div>
        ) : users.length === 0 ? (
          <div className="p-6 text-center text-xs text-slate-500">No users yet</div>
        ) : (
          <div className="divide-y divide-slate-800">
            {users.map((user) => (
              <div
                key={user.id}
                className="px-3 py-2 hover:bg-slate-800/50 transition-colors"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs text-slate-200 font-medium">{user.username}</span>
                  <span
                    className={`text-[10px] px-1.5 py-0.5 rounded border font-medium ${
                      ROLE_COLORS[user.role] || ROLE_COLORS.viewer
                    }`}
                  >
                    {user.role}
                  </span>
                </div>
                <div className="text-[10px] text-slate-500 mt-0.5">{user.email}</div>
                <div className="text-[10px] text-slate-600 mt-0.5">
                  {new Date(user.created_at).toLocaleDateString()}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
