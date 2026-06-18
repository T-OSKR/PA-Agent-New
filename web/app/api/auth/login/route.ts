import { NextRequest, NextResponse } from "next/server";
import { isAuthenticated, unauthorized, validateToken, getSession } from "@/lib/auth";
import { z } from "zod";

const LoginSchema = z.object({
  token: z.string().min(1),
});

export async function POST(req: NextRequest) {
  const body = await req.json().catch(() => null);
  const parsed = LoginSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json({ error: "Token required" }, { status: 400 });
  }

  if (!validateToken(parsed.data.token)) {
    return NextResponse.json({ error: "Invalid token" }, { status: 401 });
  }

  const session = await getSession(req);
  session.authenticated = true;
  await session.save();

  const response = NextResponse.json({ ok: true });
  // Copy Set-Cookie from iron-session response
  return response;
}
