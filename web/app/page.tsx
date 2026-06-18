"use client";

import { useEffect, useState, useCallback, Suspense } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import type { IndexItem, ItemsResponse } from "@/lib/types";
import { CATEGORIES, PRIORITY_LEVELS, ENGAGEMENT_STATES } from "@/lib/types";
import { cn, PRIORITY_CONFIG, CATEGORY_CONFIG, SOURCE_ICON, ENGAGEMENT_CONFIG, timeAgo, domain } from "@/lib/utils";
import { Search, LayoutGrid, List, RefreshCw, Brain, BarChart2, PlusCircle, LogOut } from "lucide-react";
import Link from "next/link";

function ItemCard({ item, onEngagement }: { item: IndexItem; onEngagement: (id: string, e: string) => void }) {
  const pc = PRIORITY_CONFIG[item.priority];
  const cc = CATEGORY_CONFIG[item.primary_category];

  return (
    <div className={cn(
      "bg-white rounded-xl border p-4 hover:shadow-md transition-shadow group",
      item.engagement === "pinned" ? "border-yellow-300 bg-yellow-50/30" : "border-gray-200"
    )}>
      <div className="flex items-start justify-between gap-2 mb-2">
        <div className="flex items-center gap-1.5 flex-wrap">
          <span className={cn("text-xs font-medium px-2 py-0.5 rounded-full border", pc.bg, pc.color)}>
            {pc.label}
          </span>
          <span className={cn("text-xs font-medium px-2 py-0.5 rounded-full", cc.color)}>
            {cc.icon} {cc.label}
          </span>
          {item.secondary_categories.map((sc) => (
            <span key={sc} className="text-xs text-gray-500 bg-gray-100 px-1.5 py-0.5 rounded-full">
              {CATEGORY_CONFIG[sc]?.label ?? sc}
            </span>
          ))}
        </div>
        <span className="text-xs text-gray-400 shrink-0">{SOURCE_ICON[item.source] ?? "🔗"}</span>
      </div>

      <Link href={`/item/${item.id}`} className="block group-hover:text-brand-600 transition-colors">
        <h3 className="font-semibold text-gray-900 text-sm leading-snug line-clamp-2 mb-1">
          {item.title || item.url}
        </h3>
      </Link>

      <p className="text-xs text-gray-500 line-clamp-2 mb-3">{item.gist}</p>

      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-xs text-gray-400">
          <span>{domain(item.url)}</span>
          <span>·</span>
          <span>{timeAgo(item.saved_at)}</span>
          {item.engagement !== "none" && (
            <>
              <span>·</span>
              <span>{ENGAGEMENT_CONFIG[item.engagement]?.icon}</span>
            </>
          )}
        </div>
        <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
          {(["done", "pinned", "skip"] as const).map((e) => (
            <button
              key={e}
              onClick={() => onEngagement(item.id, e)}
              title={ENGAGEMENT_CONFIG[e].label}
              className="text-sm hover:scale-110 transition-transform"
            >
              {ENGAGEMENT_CONFIG[e].icon}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

function ItemRow({ item, onEngagement }: { item: IndexItem; onEngagement: (id: string, e: string) => void }) {
  const pc = PRIORITY_CONFIG[item.priority];
  const cc = CATEGORY_CONFIG[item.primary_category];

  return (
    <div className="flex items-center gap-3 px-4 py-3 bg-white border-b border-gray-100 hover:bg-gray-50 group">
      <span className={cn("text-xs font-medium px-2 py-0.5 rounded-full border shrink-0", pc.bg, pc.color)}>
        {item.priority}
      </span>
      <span className={cn("text-xs px-1.5 py-0.5 rounded-full shrink-0", cc.color)}>
        {cc.icon}
      </span>
      <Link href={`/item/${item.id}`} className="flex-1 min-w-0">
        <span className="text-sm font-medium text-gray-900 truncate block group-hover:text-brand-600">
          {item.title || item.url}
        </span>
        <span className="text-xs text-gray-400">{domain(item.url)} · {timeAgo(item.saved_at)}</span>
      </Link>
      <div className="flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity shrink-0">
        {(["done", "pinned", "skip"] as const).map((e) => (
          <button key={e} onClick={() => onEngagement(item.id, e)} title={ENGAGEMENT_CONFIG[e].label}
            className="text-sm hover:scale-110 transition-transform">
            {ENGAGEMENT_CONFIG[e].icon}
          </button>
        ))}
      </div>
    </div>
  );
}

function DashboardContent() {
  const router = useRouter();
  const searchParams = useSearchParams();

  const [data, setData] = useState<ItemsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [view, setView] = useState<"grid" | "list">("grid");

  const category   = searchParams.get("category") ?? "";
  const priority   = searchParams.get("priority") ?? "";
  const engagement = searchParams.get("engagement") ?? "";
  const q          = searchParams.get("q") ?? "";
  const page       = parseInt(searchParams.get("page") ?? "1", 10);

  const fetchItems = useCallback(async () => {
    setLoading(true);
    const params = new URLSearchParams();
    if (category)   params.set("category", category);
    if (priority)   params.set("priority", priority);
    if (engagement) params.set("engagement", engagement);
    if (q)          params.set("q", q);
    params.set("page", String(page));
    try {
      const res = await fetch(`/api/items?${params}`);
      if (res.status === 401) { router.push("/login"); return; }
      setData(await res.json());
    } finally {
      setLoading(false);
    }
  }, [category, priority, engagement, q, page, router]);

  useEffect(() => { fetchItems(); }, [fetchItems]);

  function setParam(key: string, value: string) {
    const p = new URLSearchParams(searchParams.toString());
    if (value) p.set(key, value); else p.delete(key);
    p.delete("page");
    router.push(`/?${p}`);
  }

  async function handleEngagement(id: string, eng: string) {
    await fetch(`/api/items/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ engagement: eng }),
    });
    fetchItems();
  }

  async function handleLogout() {
    await fetch("/api/auth/logout", { method: "POST" });
    router.push("/login");
  }

  const items = data?.items ?? [];
  const total = data?.total ?? 0;
  const totalPages = Math.ceil(total / 30);

  return (
    <div className="min-h-screen flex flex-col">
      {/* Top nav */}
      <header className="bg-white border-b border-gray-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 h-14 flex items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <Brain size={20} className="text-brand-600" />
            <span className="font-bold text-gray-900">PA-Agent</span>
          </div>
          <div className="flex-1 max-w-md">
            <div className="relative">
              <Search size={14} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
              <input
                type="search"
                placeholder="Search titles, summaries, notes…"
                value={q}
                onChange={(e) => setParam("q", e.target.value)}
                className="w-full pl-8 pr-3 py-1.5 text-sm border border-gray-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand-500"
              />
            </div>
          </div>
          <div className="flex items-center gap-2">
            <Link href="/submit" className="flex items-center gap-1.5 text-sm text-gray-600 hover:text-brand-600 px-2 py-1.5 rounded-lg hover:bg-gray-100">
              <PlusCircle size={15} /> Save
            </Link>
            <Link href="/stats" className="flex items-center gap-1.5 text-sm text-gray-600 hover:text-brand-600 px-2 py-1.5 rounded-lg hover:bg-gray-100">
              <BarChart2 size={15} /> Stats
            </Link>
            <button onClick={handleLogout} className="flex items-center gap-1.5 text-sm text-gray-400 hover:text-gray-600 px-2 py-1.5 rounded-lg hover:bg-gray-100">
              <LogOut size={15} />
            </button>
          </div>
        </div>
      </header>

      {/* Filter bar */}
      <div className="bg-white border-b border-gray-100 sticky top-14 z-10">
        <div className="max-w-7xl mx-auto px-4 py-2 flex items-center gap-2 overflow-x-auto">
          {/* Category pills */}
          <button onClick={() => setParam("category", "")}
            className={cn("px-3 py-1 rounded-full text-xs font-medium whitespace-nowrap transition-colors",
              !category ? "bg-brand-600 text-white" : "bg-gray-100 text-gray-600 hover:bg-gray-200")}>
            All
          </button>
          {CATEGORIES.map((c) => (
            <button key={c} onClick={() => setParam("category", c === category ? "" : c)}
              className={cn("px-3 py-1 rounded-full text-xs font-medium whitespace-nowrap transition-colors",
                category === c ? "bg-brand-600 text-white" : "bg-gray-100 text-gray-600 hover:bg-gray-200")}>
              {CATEGORY_CONFIG[c].icon} {CATEGORY_CONFIG[c].label}
            </button>
          ))}
          <div className="w-px h-4 bg-gray-200 mx-1 shrink-0" />
          {/* Priority filter */}
          <select value={priority} onChange={(e) => setParam("priority", e.target.value)}
            className="text-xs border border-gray-200 rounded-lg px-2 py-1 bg-white focus:outline-none focus:ring-1 focus:ring-brand-500">
            <option value="">All priorities</option>
            {PRIORITY_LEVELS.map((p) => <option key={p} value={p}>{p}</option>)}
          </select>
          {/* Engagement filter */}
          <select value={engagement} onChange={(e) => setParam("engagement", e.target.value)}
            className="text-xs border border-gray-200 rounded-lg px-2 py-1 bg-white focus:outline-none focus:ring-1 focus:ring-brand-500">
            <option value="">All</option>
            <option value="none">Unread</option>
            <option value="pinned">Pinned ⭐</option>
            <option value="done">Done ✅</option>
            <option value="skip">Skipped ❌</option>
          </select>
          <div className="ml-auto flex items-center gap-1 shrink-0">
            <button onClick={() => setView("grid")} className={cn("p-1.5 rounded", view === "grid" ? "bg-gray-200" : "hover:bg-gray-100")}>
              <LayoutGrid size={14} />
            </button>
            <button onClick={() => setView("list")} className={cn("p-1.5 rounded", view === "list" ? "bg-gray-200" : "hover:bg-gray-100")}>
              <List size={14} />
            </button>
            <button onClick={fetchItems} className="p-1.5 rounded hover:bg-gray-100">
              <RefreshCw size={14} className={loading ? "animate-spin" : ""} />
            </button>
          </div>
        </div>
      </div>

      {/* Content */}
      <main className="flex-1 max-w-7xl mx-auto w-full px-4 py-6">
        {loading && items.length === 0 ? (
          <div className="flex items-center justify-center h-64 text-gray-400">Loading…</div>
        ) : items.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-64 text-gray-400 gap-2">
            <Brain size={32} className="opacity-30" />
            <p>No items match your filters.</p>
          </div>
        ) : view === "grid" ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
            {items.map((item) => (
              <ItemCard key={item.id} item={item} onEngagement={handleEngagement} />
            ))}
          </div>
        ) : (
          <div className="bg-white rounded-xl border border-gray-200 overflow-hidden">
            {items.map((item) => (
              <ItemRow key={item.id} item={item} onEngagement={handleEngagement} />
            ))}
          </div>
        )}

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-center gap-2 mt-8">
            <button disabled={page <= 1} onClick={() => setParam("page", String(page - 1))}
              className="px-3 py-1.5 text-sm border border-gray-200 rounded-lg disabled:opacity-40 hover:bg-gray-50">
              Previous
            </button>
            <span className="text-sm text-gray-500">Page {page} of {totalPages} · {total} items</span>
            <button disabled={page >= totalPages} onClick={() => setParam("page", String(page + 1))}
              className="px-3 py-1.5 text-sm border border-gray-200 rounded-lg disabled:opacity-40 hover:bg-gray-50">
              Next
            </button>
          </div>
        )}
      </main>
    </div>
  );
}

export default function DashboardPage() {
  return (
    <Suspense fallback={<div className="min-h-screen flex items-center justify-center text-gray-400">Loading…</div>}>
      <DashboardContent />
    </Suspense>
  );
}
