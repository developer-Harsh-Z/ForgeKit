'use client';

import { useState } from 'react';
import {
  File,
  Folder,
  ChevronRight,
  ChevronDown,
  Plus,
  Trash2,
} from 'lucide-react';

interface FileTreeProps {
  files: Record<string, string>;
  activeFile: string;
  onSelect: (filename: string) => void;
  onNewFile?: () => void;
  onDeleteFile?: (filename: string) => void;
}

export default function FileTree({
  files,
  activeFile,
  onSelect,
  onNewFile,
  onDeleteFile,
}: FileTreeProps) {
  const [expanded, setExpanded] = useState(true);

  const getFileIcon = (filename: string) => {
    const ext = filename.split('.').pop()?.toLowerCase();
    const colors: Record<string, string> = {
      py: 'text-yellow-400',
      js: 'text-yellow-300',
      jsx: 'text-cyan-400',
      ts: 'text-blue-400',
      tsx: 'text-cyan-400',
      html: 'text-orange-400',
      css: 'text-purple-400',
      json: 'text-green-400',
      md: 'text-slate-300',
      yaml: 'text-pink-400',
      yml: 'text-pink-400',
    };
    return colors[ext || ''] || 'text-slate-400';
  };

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between px-3 py-2 border-b border-slate-800">
        <button
          onClick={() => setExpanded(!expanded)}
          className="flex items-center gap-1 text-xs text-slate-400 uppercase tracking-wider hover:text-slate-200"
        >
          {expanded ? (
            <ChevronDown className="w-3 h-3" />
          ) : (
            <ChevronRight className="w-3 h-3" />
          )}
          Explorer
        </button>
        {onNewFile && (
          <button
            onClick={onNewFile}
            className="p-1 rounded text-slate-500 hover:text-slate-300 hover:bg-slate-800"
          >
            <Plus className="w-3.5 h-3.5" />
          </button>
        )}
      </div>

      {expanded && (
        <div className="flex-1 overflow-y-auto py-1">
          {Object.keys(files).map((filename) => (
            <div
              key={filename}
              className="group flex items-center"
            >
              <button
                onClick={() => onSelect(filename)}
                className={`flex-1 flex items-center gap-2 px-3 py-1 text-sm text-left transition-colors ${
                  activeFile === filename
                    ? 'bg-slate-700/50 text-white border-l-2 border-blue-500'
                    : 'text-slate-300 hover:bg-slate-800/50 border-l-2 border-transparent'
                }`}
              >
                <File className={`w-4 h-4 shrink-0 ${getFileIcon(filename)}`} />
                <span className="truncate">{filename}</span>
              </button>
              {onDeleteFile && (
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteFile(filename);
                  }}
                  className="p-1 mr-1 rounded text-slate-600 hover:text-red-400 hover:bg-slate-800 opacity-0 group-hover:opacity-100 transition-opacity"
                >
                  <Trash2 className="w-3 h-3" />
                </button>
              )}
            </div>
          ))}

          {Object.keys(files).length === 0 && (
            <div className="px-3 py-4 text-xs text-slate-500 text-center">
              No files yet. Click + to create one.
            </div>
          )}
        </div>
      )}
    </div>
  );
}
