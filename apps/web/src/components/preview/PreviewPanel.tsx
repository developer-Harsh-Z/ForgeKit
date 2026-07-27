'use client';

import { useState, useMemo } from 'react';
import { Monitor, Smartphone, RefreshCw, ExternalLink, Copy, Check } from 'lucide-react';

interface PreviewPanelProps {
  files: Record<string, string>;
  activeFile: string;
}

export default function PreviewPanel({ files, activeFile }: PreviewPanelProps) {
  const [viewMode, setViewMode] = useState<'desktop' | 'mobile'>('desktop');
  const [key, setKey] = useState(0);
  const [copied, setCopied] = useState(false);

  const previewSrc = useMemo(() => {
    const htmlFile = files['index.html'];
    if (htmlFile) {
      const cssContent = files['styles.css'] || files['style.css'] || '';
      const enhancedHtml = htmlFile.replace('</head>', `<style>${cssContent}</style></head>`);
      return `data:text/html,${encodeURIComponent(enhancedHtml)}`;
    }
    const content = files[activeFile] || 'No preview available';
    return `data:text/html,${encodeURIComponent(`<!DOCTYPE html>
<html><head><style>
  body { font-family: 'Fira Code', monospace; margin: 0; padding: 24px; background: #0a0a0f; color: #e2e8f0; font-size: 14px; }
  pre { white-space: pre-wrap; word-break: break-word; line-height: 1.6; }
  .header { color: #64748b; font-size: 12px; margin-bottom: 16px; padding-bottom: 8px; border-bottom: 1px solid #1e293b; }
</style></head><body>
  <div class="header">Preview: ${activeFile}</div>
  <pre>${content.replace(/</g, '&lt;').replace(/>/g, '&gt;')}</pre>
</body></html>`)}`;
  }, [files, activeFile]);

  const handlePopOut = () => {
    window.open(previewSrc, '_blank', 'width=1200,height=800');
  };

  const handleCopyUrl = () => {
    navigator.clipboard.writeText(previewSrc);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between px-3 py-2 border-b border-slate-800">
        <span className="text-xs text-slate-400 font-medium">Preview</span>
        <div className="flex items-center gap-1">
          <button
            onClick={() => setViewMode('desktop')}
            className={`p-1 rounded transition-colors ${viewMode === 'desktop' ? 'bg-slate-700 text-white' : 'text-slate-500 hover:bg-slate-800'}`}
            title="Desktop view"
          >
            <Monitor className="w-3.5 h-3.5" />
          </button>
          <button
            onClick={() => setViewMode('mobile')}
            className={`p-1 rounded transition-colors ${viewMode === 'mobile' ? 'bg-slate-700 text-white' : 'text-slate-500 hover:bg-slate-800'}`}
            title="Mobile view"
          >
            <Smartphone className="w-3.5 h-3.5" />
          </button>
          <div className="w-px h-4 bg-slate-700 mx-1" />
          <button onClick={() => setKey((k) => k + 1)} className="p-1 rounded text-slate-500 hover:bg-slate-800 transition-colors" title="Refresh">
            <RefreshCw className="w-3.5 h-3.5" />
          </button>
          <button onClick={handlePopOut} className="p-1 rounded text-slate-500 hover:bg-slate-800 transition-colors" title="Pop out to new window">
            <ExternalLink className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
      <div className="flex-1 p-2 overflow-hidden">
        <div className={`h-full rounded-lg border border-slate-700 overflow-hidden bg-white ${viewMode === 'mobile' ? 'max-w-[375px] mx-auto' : ''}`}>
          <iframe key={key} src={previewSrc} className="w-full h-full border-0" title="Preview" sandbox="allow-scripts allow-same-origin" />
        </div>
      </div>
    </div>
  );
}
