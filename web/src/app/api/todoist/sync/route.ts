import { NextResponse } from "next/server";
import { syncBacklog } from "@/lib/todoist";

export async function POST() {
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
    return NextResponse.json({ ok: true, ...result });
  } catch (error) {
    return NextResponse.json(
      { ok: false, error: error instanceof Error ? error.message : "Unknown error" },
      { status: 500 },
    );
  }
}

export async function GET() {
  return POST();
}
