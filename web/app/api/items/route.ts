import { NextRequest, NextResponse } from "next/server";
import { isAuthenticated, unauthorized } from "@/lib/auth";
import { readManyJsonFiles } from "@/lib/github";
import { filterItems } from "@/lib/utils";
import type { IndexItem } from "@/lib/types";
import { CATEGORIES } from "@/lib/types";

const PER_PAGE = 30;

export async function GET(req: NextRequest) {
  if (!(await isAuthenticated(req))) return unauthorized();

  const { searchParams } = req.nextUrl;
  const category   = searchParams.get("category") ?? undefined;
  const priority   = searchParams.get("priority") ?? undefined;
  const engagement = searchParams.get("engagement") ?? undefined;
  const tier       = searchParams.get("tier") ?? undefined;
  const source     = searchParams.get("source") ?? undefined;
  const q          = searchParams.get("q") ?? undefined;
  const page       = Math.max(1, parseInt(searchParams.get("page") ?? "1", 10));
  const includeWarm = searchParams.get("include_warm") === "true";

  // Load hot index files in parallel
  const hotPaths = CATEGORIES.map((c) => `index/${c}.json`);
  const hotArrays = await readManyJsonFiles<IndexItem[]>(hotPaths);
  let items: IndexItem[] = hotArrays.flat();

  // Optionally include warm tier
  if (includeWarm) {
    const warmPaths = CATEGORIES.map((c) => `archive/warm/${c}.json`);
    const warmArrays = await readManyJsonFiles<IndexItem[]>(warmPaths);
    items = items.concat(warmArrays.flat());
  }

  // Filter
  const filtered = filterItems(items, { category, priority, engagement, tier, source, q });

  // Sort: pinned first, then by saved_at desc
  filtered.sort((a, b) => {
    if (a.engagement === "pinned" && b.engagement !== "pinned") return -1;
    if (b.engagement === "pinned" && a.engagement !== "pinned") return 1;
    return b.saved_at.localeCompare(a.saved_at);
  });

  const total = filtered.length;
  const start = (page - 1) * PER_PAGE;
  const paged = filtered.slice(start, start + PER_PAGE);

  return NextResponse.json({ items: paged, total, page, per_page: PER_PAGE });
}
