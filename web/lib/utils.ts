import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";
import { formatDistanceToNow, parseISO } from "date-fns";
import type { IndexItem, Category, Priority, Engagement } from "./types";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function timeAgo(isoString: string | null): string {
  if (!isoString) return "unknown";
  try {
    return formatDistanceToNow(parseISO(isoString), { addSuffix: true });
  } catch {
    return "unknown";
  }
}

export function domain(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

export const PRIORITY_CONFIG: Record<Priority, { label: string; color: string; bg: string }> = {
  READ:    { label: "✅ READ",    color: "text-green-700",  bg: "bg-green-50 border-green-200" },
  SKIM:    { label: "👀 SKIM",    color: "text-blue-700",   bg: "bg-blue-50 border-blue-200" },
  SKIP:    { label: "⏭ SKIP",    color: "text-gray-500",   bg: "bg-gray-50 border-gray-200" },
  HOLD:    { label: "⏸ HOLD",    color: "text-yellow-700", bg: "bg-yellow-50 border-yellow-200" },
  EXPIRED: { label: "🗓 EXPIRED", color: "text-red-500",    bg: "bg-red-50 border-red-200" },
};

export const CATEGORY_CONFIG: Record<Category, { label: string; icon: string; color: string }> = {
  ai:        { label: "AI",        icon: "📁", color: "bg-purple-100 text-purple-800" },
  hacking:   { label: "Hacking",   icon: "💻", color: "bg-red-100 text-red-800" },
  astrology: { label: "Astrology", icon: "🔮", color: "bg-indigo-100 text-indigo-800" },
  other:     { label: "Other",     icon: "📦", color: "bg-gray-100 text-gray-700" },
};

export const SOURCE_ICON: Record<string, string> = {
  discord:    "💬",
  telegram:   "✈️",
  reddit:     "🤖",
  youtube:    "▶️",
  web:        "🌐",
  bookmarklet:"🔖",
  manual:     "⌨️",
  pocket:     "📥",
  raindrop:   "💧",
};

export const ENGAGEMENT_CONFIG: Record<Engagement, { label: string; icon: string }> = {
  none:     { label: "Unread",    icon: "○" },
  done:     { label: "Done",      icon: "✅" },
  "re-read":{ label: "Re-read",   icon: "🔁" },
  pinned:   { label: "Pinned",    icon: "⭐" },
  skip:     { label: "Skipped",   icon: "❌" },
  later:    { label: "Later",     icon: "🤔" },
};

/** Filter and sort items client-side. */
export function filterItems(
  items: IndexItem[],
  opts: {
    category?: string;
    priority?: string;
    engagement?: string;
    tier?: string;
    source?: string;
    q?: string;
  },
): IndexItem[] {
  return items.filter((item) => {
    if (opts.category && item.primary_category !== opts.category) return false;
    if (opts.priority && item.priority !== opts.priority) return false;
    if (opts.engagement && item.engagement !== opts.engagement) return false;
    if (opts.tier && item.tier !== opts.tier) return false;
    if (opts.source && item.source !== opts.source) return false;
    if (opts.q) {
      const q = opts.q.toLowerCase();
      const haystack = `${item.title} ${item.gist} ${item.url} ${item.note ?? ""} ${item.user_note ?? ""}`.toLowerCase();
      if (!haystack.includes(q)) return false;
    }
    return true;
  });
}
