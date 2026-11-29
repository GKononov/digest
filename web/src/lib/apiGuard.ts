import { requireIdentity } from "../../cursor/identity";

const syncHits = new Map<string, { count: number; resetAt: number }>();

export async function requireAppViewer(request: Request) {
  const identity = await requireIdentity(request);
  if (identity instanceof Response) return identity;
  return identity;
}

/** Basic CSRF guard for cookie-authenticated browser POSTs. */
export function assertSameOrigin(request: Request): Response | null {
  const site = request.headers.get("sec-fetch-site");
  if (site === "same-origin" || site === "same-site" || site === "none") {
    return null;
  }

  const origin = request.headers.get("origin");
  if (!origin) {
    // Non-browser clients with verified identity and no Origin are allowed only with explicit header.
    if (request.headers.get("x-requested-with") === "agent-watch") return null;
    return Response.json({ ok: false, error: "Missing origin" }, { status: 403 });
  }

  try {
    const reqHost = new URL(request.url).host;
    const originHost = new URL(origin).host;
    if (reqHost === originHost) return null;
  } catch {
    return Response.json({ ok: false, error: "Invalid origin" }, { status: 403 });
  }
  return Response.json({ ok: false, error: "Cross-site request blocked" }, { status: 403 });
}

export function rateLimit(key: string, limit = 10, windowMs = 60_000): Response | null {
  const now = Date.now();
  const row = syncHits.get(key);
  if (!row || row.resetAt <= now) {
    syncHits.set(key, { count: 1, resetAt: now + windowMs });
    return null;
  }
  if (row.count >= limit) {
    return Response.json({ ok: false, error: "Too many requests" }, { status: 429 });
  }
  row.count += 1;
  return null;
}

export function publicErrorMessage(error: unknown): string {
  if (!(error instanceof Error)) return "Request failed";
  // Never forward upstream response bodies (may contain account details).
  if (error.message.startsWith("Todoist ")) return "Todoist request failed";
  return "Request failed";
}
