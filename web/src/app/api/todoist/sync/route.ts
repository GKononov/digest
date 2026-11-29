import { NextResponse } from "next/server";
import { assertSameOrigin, publicErrorMessage, rateLimit, requireAppViewer } from "@/lib/apiGuard";
import { syncBacklog } from "@/lib/todoist";

export async function POST(request: Request) {
  const identity = await requireAppViewer(request);
  if (identity instanceof Response) return identity;

  const csrf = assertSameOrigin(request);
  if (csrf) return csrf;

  const limited = rateLimit(`sync:${identity.sub}`, 5, 60_000);
  if (limited) return limited;

  const token = process.env.TODOIST_API_TOKEN?.trim();
  if (!token) {
    return NextResponse.json(
      {
        ok: false,
        error: "TODOIST_API_TOKEN is not configured",
        hint: "Add the secret and republish, or use mock backlog from improvement_tickets.json",
      },
      { status: 503 },
    );
  }

  try {
    const result = await syncBacklog(token);
    return NextResponse.json(
      { ok: true, ...result },
      { headers: { "cache-control": "private, no-store" } },
    );
  } catch (error) {
    return NextResponse.json(
      { ok: false, error: publicErrorMessage(error) },
      { status: 500, headers: { "cache-control": "private, no-store" } },
    );
  }
}
