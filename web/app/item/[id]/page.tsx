"use client";

import { useEffect, useState, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import type { IndexItem } from "@/lib/types";
import { cn, PRIORITY_CONFIG, CATEGORY_CONFIG, SOURCE_ICON, ENGAGEMENT_CONFIG, timeAgo, domain } from "@/lib/utils";
import { ArrowLeft, ExternalLink, Star, Check, X, RefreshCw, Clock, StickyNote, Highlighter } from "lucide-react";
import Link from "next/link";

function ArticleContent({ url, content_type }: { url: string; content_type: string }) {
  const [html, setHtml] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (content_type === "video") {
      setLoading(false);
      return;
    }
    fetch(`/api/fetch-article?url=${encodeURIComponent(url)}`)
      .then((r) => r.json())
      .then((d) => setHtml(d.html ?? null))
      .catch(() => setHtml(null))
      .finally(() => setLoading(false));
  }, [url, content_type]);

  if (content_type === "video") {
    const videoId = url.match(/(?:v=|youtu\.be\/)([a-zA-Z0-9_-]{11})/)?.[1];
    if (videoId) {
      return (
        <div className="aspect-video w-full rounded-xl overflow-hidden bg-black">
          <iframe
            src={`https://www.youtube.com/embed/${videoId}`}
            className="w-full h-full"
            allowFullScreen
            title="YouTube video"
          />
        </div>
      );
    }
  }

  if (loading) {
    return (
      <div className="space-y-3 animate-pulse">
        {[...Array(8)].map((_, i) => (
          <div key={i} className={`h-4 bg-gray-200 rounded ${i % 3 === 2 ? "w-3/4" : "w-full"}`} />
        ))}
      </div>
    );
  }

  if (!html) {
    return (
      <div className="text-center py-12 text-gray-400 space-y-2">
        <p>Could not load article content.</p>
        <a href={url} target="_blank" rel="noopener noreferrer"
          className="text-brand-600 hover:underline text-sm inline-flex items-center gap-1">
          Open original <ExternalLink size={12} />
        </a>
      </div>
    );
  }

  return (
    <div
      className="article-body"
      dangerouslySetInnerHTML={{ __html: html }}
    />
  );
}

export default function ItemPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [item, setItem] = useState<IndexItem | null>(null);
  const [loading, setLoading] = useState(true);
  const [note, setNote] = useState("");
  const [noteSaving, setNoteSaving] = useState(false);
  const [noteSaved, setNoteSaved] = useState(false);
  const noteTimer = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    fetch(`/api/items/${id}`)
      .then((r) => {
        if (r.status === 401) { router.push("/login"); return null; }
        if (!r.ok) { router.push("/"); return null; }
        return r.json();
      })
      .then((data) => {
        if (data) { setItem(data); setNote(data.user_note ?? ""); }
      })
      .finally(() => setLoading(false));
  }, [id, router]);

  async function setEngagement(eng: string) {
    if (!item) return;
    const res = await fetch(`/api/items/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ engagement: eng }),
    });
    if (res.ok) setItem(await res.json());
  }

  function handleNoteChange(val: string) {
    setNote(val);
    setNoteSaved(false);
    if (noteTimer.current) clearTimeout(noteTimer.current);
    noteTimer.current = setTimeout(async () => {
      setNoteSaving(true);
      const res = await fetch(`/api/items/${id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ user_note: val }),
      });
      if (res.ok) { setItem(await res.json()); setNoteSaved(true); }
      setNoteSaving(false);
    }, 800);
  }

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-gray-400">
        Loading…
      </div>
    );
  }

  if (!item) return null;

  const pc = PRIORITY_CONFIG[item.priority];
  const cc = CATEGORY_CONFIG[item.primary_category];

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Top bar */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-6xl mx-auto px-4 h-12 flex items-center gap-3">
          <button onClick={() => router.back()} className="p-1.5 rounded-lg hover:bg-gray-100 text-gray-500">
            <ArrowLeft size={16} />
          </button>
          <span className="text-sm text-gray-500 truncate flex-1">{item.title || item.url}</span>
          <a href={item.url} target="_blank" rel="noopener noreferrer"
            className="flex items-center gap-1.5 text-xs text-gray-500 hover:text-brand-600 px-2 py-1.5 rounded-lg hover:bg-gray-100">
            <ExternalLink size={13} /> Open original
          </a>
        </div>
      </header>

      <div className="max-w-6xl mx-auto px-4 py-6 flex gap-6">
        {/* Article content */}
        <main className="flex-1 min-w-0">
          <div className="bg-white rounded-2xl border border-gray-200 p-8">
            <h1 className="text-2xl font-bold text-gray-900 mb-2 leading-tight">
              {item.title || item.url}
            </h1>
            <div className="flex items-center gap-2 text-xs text-gray-400 mb-6">
              <span>{SOURCE_ICON[item.source] ?? "🔗"} {item.source}</span>
              <span>·</span>
              <span>{domain(item.url)}</span>
              <span>·</span>
              <span>{timeAgo(item.saved_at)}</span>
            </div>

            {/* Gist */}
            <div className="bg-blue-50 border border-blue-100 rounded-xl p-4 mb-6">
              <p className="text-sm text-blue-800 leading-relaxed">{item.gist}</p>
              {item.is_partial && (
                <p className="text-xs text-blue-500 mt-1">⚠️ Summary based on title only — content was unavailable.</p>
              )}
            </div>

            <ArticleContent url={item.url} content_type={item.content_type} />
          </div>
        </main>

        {/* Sidebar */}
        <aside className="w-72 shrink-0 space-y-4">
          {/* Engagement */}
          <div className="bg-white rounded-2xl border border-gray-200 p-4">
            <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-3">Mark as</h3>
            <div className="grid grid-cols-2 gap-2">
              {(["done", "re-read", "pinned", "skip", "later"] as const).map((e) => (
                <button
                  key={e}
                  onClick={() => setEngagement(e)}
                  className={cn(
                    "flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border transition-colors",
                    item.engagement === e
                      ? "bg-brand-600 text-white border-brand-600"
                      : "bg-white text-gray-600 border-gray-200 hover:border-brand-300 hover:text-brand-600"
                  )}
                >
                  {ENGAGEMENT_CONFIG[e].icon} {ENGAGEMENT_CONFIG[e].label}
                </button>
              ))}
            </div>
          </div>

          {/* Metadata */}
          <div className="bg-white rounded-2xl border border-gray-200 p-4 space-y-3">
            <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wide">Details</h3>
            <div className="space-y-2 text-sm">
              <div className="flex justify-between">
                <span className="text-gray-500">Priority</span>
                <span className={cn("font-medium text-xs", pc.color)}>{pc.label}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Category</span>
                <span className={cn("text-xs px-2 py-0.5 rounded-full", cc.color)}>{cc.icon} {cc.label}</span>
              </div>
              {item.secondary_categories.length > 0 && (
                <div className="flex justify-between">
                  <span className="text-gray-500">Also</span>
                  <span className="text-xs text-gray-600">{item.secondary_categories.join(", ")}</span>
                </div>
              )}
              <div className="flex justify-between">
                <span className="text-gray-500">Source</span>
                <span className="text-xs text-gray-600">{SOURCE_ICON[item.source]} {item.source}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Saved</span>
                <span className="text-xs text-gray-600">{timeAgo(item.saved_at)}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-gray-500">Tier</span>
                <span className="text-xs text-gray-600 capitalize">{item.tier}</span>
              </div>
            </div>
            {item.priority_reason && (
              <p className="text-xs text-gray-400 border-t border-gray-100 pt-2 italic">
                "{item.priority_reason}"
              </p>
            )}
            {item.note && (
              <p className="text-xs text-gray-600 border-t border-gray-100 pt-2">
                📝 {item.note}
              </p>
            )}
          </div>

          {/* Personal note */}
          <div className="bg-white rounded-2xl border border-gray-200 p-4">
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wide flex items-center gap-1.5">
                <StickyNote size={12} /> Your note
              </h3>
              {noteSaving && <span className="text-xs text-gray-400">Saving…</span>}
              {noteSaved && <span className="text-xs text-green-500">Saved ✓</span>}
            </div>
            <textarea
              value={note}
              onChange={(e) => handleNoteChange(e.target.value)}
              placeholder="Add a personal note…"
              rows={4}
              className="w-full text-sm border border-gray-200 rounded-lg p-2.5 resize-none focus:outline-none focus:ring-2 focus:ring-brand-500 placeholder-gray-300"
            />
          </div>

          {/* Highlights */}
          {item.highlights.length > 0 && (
            <div className="bg-white rounded-2xl border border-gray-200 p-4">
              <h3 className="text-xs font-semibold text-gray-500 uppercase tracking-wide mb-2 flex items-center gap-1.5">
                <Highlighter size={12} /> Highlights
              </h3>
              <ul className="space-y-2">
                {item.highlights.map((h, i) => (
                  <li key={i} className="text-xs text-gray-700 bg-yellow-50 border border-yellow-100 rounded-lg px-2.5 py-2">
                    "{h}"
                  </li>
                ))}
              </ul>
            </div>
          )}
        </aside>
      </div>
    </div>
  );
}
