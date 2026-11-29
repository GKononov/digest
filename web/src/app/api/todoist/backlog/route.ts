import { NextResponse } from "next/server";
import { publicErrorMessage, rateLimit, requireAppViewer } from "@/lib/apiGuard";
import { findProject, getTicketDefs, listOpenTasks } from "@/lib/todoist";

export async function GET(request: Request) {
  const identity = await requireAppViewer(request);
  if (identity instanceof Response) return identity;

  const limited = rateLimit(`backlog:${identity.sub}`, 30, 60_000);
  if (limited) return limited;

  const token = process.env.TODOIST_API_TOKEN?.trim();
  if (!token) {
    const defs = getTicketDefs().sort((a, b) => b.priority - a.priority);
    return NextResponse.json(
      {
        ok: true,
        mock: true,
        project: { name: "Agent Watch Improvements" },
        openTasks: defs.map((t) => ({
          id: `mock-${t.key}`,
          content: `[${t.key}] ${t.title}`,
          description: t.description,
          priority: t.priority,
          labels: t.labels,
        })),
      },
      { headers: { "cache-control": "private, no-store" } },
    );
  }

  try {
    // Read-only: never create projects/tasks from backlog GET.
    const project = await findProject(token);
    if (!project) {
      return NextResponse.json(
        {
          ok: true,
          mock: false,
          project: null,
          openTasks: [],
          hint: "Project missing. Use Sync Todoist (POST) to create it.",
        },
        { headers: { "cache-control": "private, no-store" } },
      );
    }

    const openTasks = await listOpenTasks(token, project.id);
    openTasks.sort((a, b) => (b.priority || 1) - (a.priority || 1));
    return NextResponse.json(
      {
        ok: true,
        mock: false,
        project: { id: project.id, name: project.name, url: project.url },
        openTasks: openTasks.map((t) => ({
          id: t.id,
          content: t.content,
          description: t.description || "",
          priority: t.priority || 1,
          labels: t.labels || [],
          url: t.url,
        })),
      },
      { headers: { "cache-control": "private, no-store" } },
    );
  } catch (error) {
    return NextResponse.json(
      { ok: false, error: publicErrorMessage(error) },
      { status: 500, headers: { "cache-control": "private, no-store" } },
    );
  }
}
