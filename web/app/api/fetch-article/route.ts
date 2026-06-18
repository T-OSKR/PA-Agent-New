import { NextRequest, NextResponse } from "next/server";
import { isAuthenticated, unauthorized } from "@/lib/auth";

/**
 * Server-side article fetcher using @mozilla/readability.
 * Proxies the fetch through the server to avoid CORS issues.
 * Returns cleaned HTML suitable for the article reader.
 */
export async function GET(req: NextRequest) {
  if (!(await isAuthenticated(req))) return unauthorized();

  const url = req.nextUrl.searchParams.get("url");
  if (!url) return NextResponse.json({ error: "url required" }, { status: 400 });

  try {
    const response = await fetch(url, {
      headers: {
        "User-Agent": "Mozilla/5.0 (compatible; PA-Agent/2.0)",
        "Accept": "text/html,application/xhtml+xml",
      },
      signal: AbortSignal.timeout(15000),
    });

    if (!response.ok) {
      return NextResponse.json({ html: null, error: `HTTP ${response.status}` });
    }

    const rawHtml = await response.text();

    // Use JSDOM + Readability to extract article content
    const { JSDOM } = await import("jsdom");
    const { Readability } = await import("@mozilla/readability");

    const dom = new JSDOM(rawHtml, { url });
    const reader = new Readability(dom.window.document);
    const article = reader.parse();

    if (!article) {
      return NextResponse.json({ html: null, error: "Could not extract article" });
    }

    return NextResponse.json({ html: article.content, title: article.title });
  } catch (err: unknown) {
    const message = err instanceof Error ? err.message : "Unknown error";
    return NextResponse.json({ html: null, error: message });
  }
}
