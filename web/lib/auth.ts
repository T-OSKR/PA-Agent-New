/**
 * Authentication helpers.
 *
 * Single-user auth via a secret API_TOKEN stored in Vercel env vars.
 * Session stored in an httpOnly cookie via iron-session.
 *
 * Usage in API routes:
 *   const session = await getSession(request);
 *   if (!session.authenticated) return unauthorized();
 *
 * Usage in Server Components:
 *   const session = await getSessionFromCookies();
 *   if (!session.authenticated) redirect("/login");
 */

import { getIronSession, IronSession } from "iron-session";
import { cookies } from "next/headers";
import { NextRequest, NextResponse } from "next/server";

export interface SessionData {
  authenticated: boolean;
}

const sessionOptions = {
  password: process.env.SESSION_SECRET ?? "change-me-in-production-32-chars!!",
  cookieName: "pa-agent-session",
  cookieOptions: {
    secure: process.env.NODE_ENV === "production",
    httpOnly: true,
    sameSite: "lax" as const,
    maxAge: 60 * 60 * 24 * 30, // 30 days
  },
};

/** Get session from a NextRequest (for API routes). */
export async function getSession(req: NextRequest): Promise<IronSession<SessionData>> {
  const res = new NextResponse();
  return getIronSession<SessionData>(req, res, sessionOptions);
}

/** Get session from the Next.js cookies store (for Server Components). */
export async function getSessionFromCookies(): Promise<IronSession<SessionData>> {
  const cookieStore = await cookies();
  return getIronSession<SessionData>(cookieStore as any, sessionOptions);
}

/** Validate the provided token against the configured API_TOKEN. */
export function validateToken(token: string): boolean {
  const expected = process.env.API_TOKEN;
  if (!expected) return false;
  // Constant-time comparison to prevent timing attacks
  if (token.length !== expected.length) return false;
  let diff = 0;
  for (let i = 0; i < token.length; i++) {
    diff |= token.charCodeAt(i) ^ expected.charCodeAt(i);
  }
  return diff === 0;
}

/** Extract Bearer token from Authorization header. */
export function extractBearerToken(req: NextRequest): string | null {
  const auth = req.headers.get("authorization") ?? "";
  if (auth.startsWith("Bearer ")) return auth.slice(7);
  return null;
}

/** Check auth from either cookie session or Bearer token. */
export async function isAuthenticated(req: NextRequest): Promise<boolean> {
  // Check Bearer token first (for programmatic access)
  const bearer = extractBearerToken(req);
  if (bearer && validateToken(bearer)) return true;
  // Fall back to session cookie
  const session = await getSession(req);
  return session.authenticated === true;
}

/** Standard 401 response. */
export function unauthorized(): NextResponse {
  return NextResponse.json({ error: "Unauthorized" }, { status: 401 });
}
