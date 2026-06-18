import { NextRequest, NextResponse } from "next/server";
import { isAuthenticated, unauthorized } from "@/lib/auth";
import { readJsonFile, writeJsonFile } from "@/lib/github";
import { z } from "zod";
import type { IndexItem } from "@/lib/types";
import { CATEGORIES } from "@/lib/types";

const PatchSchema = z.object({
  engagement: z.enum(["none", "done", "re-read", "pinned", "skip", "later"]).optional(),
  user_note: z.string().nullable().optional(),
  highlights: z.array(z.string()).optional(),
});

async function findItem(id: string): Promise<{ item: IndexItem; path: string; sha: string; items: IndexItem[] } | null> {
  for (const cat of CATEGORIES) {
    const path = `index/${cat}.json`;
    try {
      const { data, sha } = await readJsonFile<IndexItem[]>(path);
      const items = Array.isArray(data) ? data : [];
      const item = items.find((i) => i.id === id);
      if (item) return { item, path, sha, items };
    } catch {
      // category file may be empty or missing
    }
  }
  // Also check warm tier
  for (const cat of CATEGORIES) {
    const path = `archive/warm/${cat}.json`;
    try {
      const { data, sha } = await readJsonFile<IndexItem[]>(path);
      const items = Array.isArray(data) ? data : [];
      const item = items.find((i) => i.id === id);
      if (item) return { item, path, sha, items };
    } catch {}
  }
  return null;
}

export async function GET(req: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  if (!(await isAuthenticated(req))) return unauthorized();
  const { id } = await params;
  const found = await findItem(id);
  if (!found) return NextResponse.json({ error: "Not found" }, { status: 404 });
  return NextResponse.json(found.item);
}

export async function PATCH(req: NextRequest, { params }: { params: Promise<{ id: string }> }) {
  if (!(await isAuthenticated(req))) return unauthorized();
  const { id } = await params;

  const body = await req.json().catch(() => null);
  const parsed = PatchSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json({ error: parsed.error.flatten() }, { status: 400 });
  }

  const found = await findItem(id);
  if (!found) return NextResponse.json({ error: "Not found" }, { status: 404 });

  const { item, path, sha, items } = found;
  const updates = parsed.data;

  // Apply updates
  if (updates.engagement !== undefined) {
    item.engagement = updates.engagement;
    item.engagement_updated_at = new Date().toISOString();
    if (updates.engagement === "re-read") {
      item.age_reset_at = new Date().toISOString();
    }
  }
  if (updates.user_note !== undefined) item.user_note = updates.user_note;
  if (updates.highlights !== undefined) item.highlights = updates.highlights;

  // Write back
  const updated = items.map((i) => (i.id === id ? item : i));
  await writeJsonFile(path, updated, sha, `feat: update item ${id} via web UI`);

  return NextResponse.json(item);
}
