import { NextRequest, NextResponse } from "next/server";
import { isAuthenticated, unauthorized } from "@/lib/auth";
import { readJsonFile, writeJsonFile } from "@/lib/github";
import { z } from "zod";
import type { LinkObject } from "@/lib/types";
import { v4 as uuidv4 } from "uuid";

const IntakeSchema = z.object({
  url: z.string().url("Must be a valid URL"),
  source: z.string().default("web"),
  note: z.string().optional(),
});

export async function POST(req: NextRequest) {
  if (!(await isAuthenticated(req))) return unauthorized();

  const body = await req.json().catch(() => null);
  const parsed = IntakeSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json({ error: parsed.error.flatten() }, { status: 400 });
  }

  const { url, source, note } = parsed.data;

  const link: LinkObject = {
    id: uuidv4(),
    url,
    source: source as LinkObject["source"],
    note: note ?? null,
    saved_at: new Date().toISOString(),
    processed: false,
  };

  // Read current queue, append, write back
  const { data: queue, sha } = await readJsonFile<LinkObject[]>("queue/unprocessed.json");

  // Deduplicate by URL
  const existing = Array.isArray(queue) ? queue : [];
  if (existing.some((item) => item.url === url)) {
    return NextResponse.json({ id: null, queued: false, reason: "Already in queue" });
  }

  existing.push(link);
  await writeJsonFile(
    "queue/unprocessed.json",
    existing,
    sha,
    `feat: intake ${source} link via web API`,
  );

  return NextResponse.json({ id: link.id, queued: true });
}
