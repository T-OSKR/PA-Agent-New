import { NextRequest, NextResponse } from "next/server";
import { isAuthenticated, unauthorized } from "@/lib/auth";
import { readManyJsonFiles } from "@/lib/github";
import type { IndexItem, StatsData } from "@/lib/types";
import { CATEGORIES, PRIORITY_LEVELS, ENGAGEMENT_STATES } from "@/lib/types";
import { subDays, parseISO, format } from "date-fns";

export async function GET(req: NextRequest) {
  if (!(await isAuthenticated(req))) return unauthorized();

  // Load all tiers in parallel
  const hotPaths  = CATEGORIES.map((c) => `index/${c}.json`);
  const warmPaths = CATEGORIES.map((c) => `archive/warm/${c}.json`);
  const [hotArrays, warmArrays] = await Promise.all([
    readManyJsonFiles<IndexItem[]>(hotPaths),
    readManyJsonFiles<IndexItem[]>(warmPaths),
  ]);

  const hotItems  = hotArrays.flat();
  const warmItems = warmArrays.flat();
  const allItems  = [...hotItems, ...warmItems];

  // Counts
  const by_category = Object.fromEntries(
    CATEGORIES.map((c) => [c, hotItems.filter((i) => i.primary_category === c).length])
  ) as StatsData["by_category"];

  const by_engagement = Object.fromEntries(
    ENGAGEMENT_STATES.map((e) => [e, allItems.filter((i) => i.engagement === e).length])
  ) as StatsData["by_engagement"];

  const by_priority = Object.fromEntries(
    PRIORITY_LEVELS.map((p) => [p, hotItems.filter((i) => i.priority === p).length])
  ) as StatsData["by_priority"];

  // Source breakdown
  const sourceMap: Record<string, number> = {};
  for (const item of allItems) {
    sourceMap[item.source] = (sourceMap[item.source] ?? 0) + 1;
  }

  // Read rate: (done + re-read + pinned) / total
  const engaged = allItems.filter((i) => ["done", "re-read", "pinned"].includes(i.engagement)).length;
  const read_rate = allItems.length > 0 ? Math.round((engaged / allItems.length) * 100) : 0;

  // Saved last 30 days
  const cutoff = subDays(new Date(), 30).toISOString();
  const saved_last_30d = allItems.filter((i) => i.saved_at >= cutoff).length;

  // Daily saves for chart (last 30 days)
  const dayMap: Record<string, number> = {};
  for (let i = 29; i >= 0; i--) {
    dayMap[format(subDays(new Date(), i), "yyyy-MM-dd")] = 0;
  }
  for (const item of allItems) {
    const day = item.saved_at.slice(0, 10);
    if (day in dayMap) dayMap[day]++;
  }
  const saved_by_day = Object.entries(dayMap).map(([date, count]) => ({ date, count }));

  const stats: StatsData = {
    total: allItems.length,
    total_hot: hotItems.length,
    total_warm: warmItems.length,
    total_cold: 0, // cold archive not loaded for perf
    by_category,
    by_engagement,
    by_source: sourceMap,
    by_priority,
    read_rate,
    saved_last_30d,
    saved_by_day,
  };

  return NextResponse.json(stats);
}
