import { useState } from "react";
import { ExternalLink } from "lucide-react";

export default function VSCodeButton({ path = "" }: { path?: string }) {
  const [loading, setLoading] = useState(false);

  async function openLocal() {
    setLoading(true);
    try {
      const res = await fetch("/api/vscode/open", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ path }),
      });
      const data = await res.json();
      if (!data.success && data.fallback_url) {
        window.open(data.fallback_url, "_blank");
      }
    } catch {
      const fallback = await fetch(`/api/vscode/browser?path=${encodeURIComponent(path)}`);
      const { url } = await fallback.json();
      window.open(url, "_blank");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="flex items-center gap-2">
      <button
        onClick={openLocal}
        disabled={loading}
        className="inline-flex items-center gap-1.5 rounded-md bg-blue-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
      >
        {loading ? "Opening..." : "Open in VS Code"}
      </button>
      <a
        href={`/api/vscode/browser?path=${encodeURIComponent(path)}`}
        target="_blank"
        rel="noopener noreferrer"
        className="inline-flex items-center gap-1 rounded-md border border-gray-600 px-3 py-1.5 text-sm text-gray-300 hover:bg-gray-700"
      >
        vscode.dev
        <ExternalLink className="h-3.5 w-3.5" />
      </a>
    </div>
  );
}
