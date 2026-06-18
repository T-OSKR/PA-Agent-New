"use client";

import { useState } from "react";
import { Send, Bookmark, Terminal } from "lucide-react";
import { SOURCE_ICON } from "@/lib/utils";

export default function SubmitPage() {
  const [url, setUrl] = useState("");
  const [note, setNote] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<{ ok: boolean; message: string } | null>(null);

  const appUrl = process.env.NEXT_PUBLIC_APP_URL ?? (typeof window !== "undefined" ? window.location.origin : "");

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setLoading(true);
    setResult(null);
    try {
      const res = await fetch("/api/intake", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ url, source: "web", note: note || undefined }),
      });
      const data = await res.json();
      if (res.ok && data.queued) {
        setResult({ ok: true, message: `Saved! Will be processed in the next ingest run.` });
        setUrl("");
        setNote("");
      } else if (data.reason === "Already in queue") {
        setResult({ ok: false, message: "This URL is already in the queue." });
      } else {
        setResult({ ok: false, message: "Failed to save. Check the URL and try again." });
      }
    } catch {
      setResult({ ok: false, message: "Network error. Try again." });
    } finally {
      setLoading(false);
    }
  }

  const bookmarklet = `javascript:(function(){var n=prompt('Note (optional):','');fetch('${appUrl}/api/intake',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer YOUR_TOKEN'},body:JSON.stringify({url:location.href,source:'bookmarklet',note:n||undefined})}).then(r=>r.ok?alert('✅ Saved to PA-Agent'):alert('❌ Error: '+r.status)).catch(()=>alert('❌ Network error'));})();`;

  return (
    <div className="max-w-2xl mx-auto py-10 px-4 space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Save a link</h1>
        <p className="text-gray-500 mt-1 text-sm">Add a URL to the processing queue.</p>
      </div>

      {/* Web form */}
      <div className="bg-white rounded-2xl border border-gray-200 p-6">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1.5">URL</label>
            <input
              type="url"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="https://example.com/article"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
              required
              autoFocus
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1.5">
              Note <span className="text-gray-400 font-normal">(optional)</span>
            </label>
            <input
              type="text"
              value={note}
              onChange={(e) => setNote(e.target.value)}
              placeholder="Why are you saving this?"
              className="w-full px-3 py-2 border border-gray-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-brand-500"
            />
          </div>

          {result && (
            <div className={`text-sm rounded-lg px-3 py-2 ${result.ok ? "bg-green-50 text-green-700" : "bg-red-50 text-red-700"}`}>
              {result.message}
            </div>
          )}

          <button
            type="submit"
            disabled={loading || !url}
            className="flex items-center gap-2 px-4 py-2.5 bg-brand-600 hover:bg-brand-700 disabled:opacity-50 text-white font-medium rounded-lg text-sm transition-colors"
          >
            <Send size={14} />
            {loading ? "Saving…" : "Save link"}
          </button>
        </form>
      </div>

      {/* Bookmarklet */}
      <div className="bg-white rounded-2xl border border-gray-200 p-6 space-y-4">
        <div className="flex items-center gap-2">
          <Bookmark size={18} className="text-brand-600" />
          <h2 className="font-semibold text-gray-900">Browser bookmarklet</h2>
        </div>
        <p className="text-sm text-gray-600">
          Drag this button to your bookmarks bar. Click it on any page to save the current URL instantly.
          Replace <code className="font-mono text-xs bg-gray-100 px-1 rounded">YOUR_TOKEN</code> with your API token first.
        </p>
        <div className="flex items-center gap-4">
          <a
            href={bookmarklet}
            onClick={(e) => e.preventDefault()}
            draggable
            className="inline-flex items-center gap-1.5 px-4 py-2 bg-brand-600 text-white text-sm font-medium rounded-lg cursor-grab active:cursor-grabbing select-none"
          >
            🧠 Save to PA-Agent
          </a>
          <span className="text-xs text-gray-400">← drag to bookmarks bar</span>
        </div>
        <details className="text-xs">
          <summary className="cursor-pointer text-gray-500 hover:text-gray-700">Show bookmarklet code</summary>
          <pre className="mt-2 p-3 bg-gray-50 rounded-lg overflow-x-auto text-gray-700 whitespace-pre-wrap break-all">
            {bookmarklet}
          </pre>
        </details>
      </div>

      {/* CLI */}
      <div className="bg-white rounded-2xl border border-gray-200 p-6 space-y-4">
        <div className="flex items-center gap-2">
          <Terminal size={18} className="text-brand-600" />
          <h2 className="font-semibold text-gray-900">CLI</h2>
        </div>
        <p className="text-sm text-gray-600">From the repo root:</p>
        <pre className="p-3 bg-gray-900 text-green-400 rounded-lg text-xs overflow-x-auto">
{`python scripts/cli/add_link.py "https://example.com" --note "read this weekend"
python scripts/cli/add_link.py "https://example.com" --source manual`}
        </pre>
      </div>
    </div>
  );
}
