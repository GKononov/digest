import { NextResponse } from "next/server";
import { ensureProject, getTicketDefs, listOpenTasks } from "@/lib/todoist";

export async function GET() {
  const token = process.env.TODOIST_API_TOKEN?.trim();
  if (!token) {
    const defs = getTicketDefs().sort((a, b) => b.priority - a.priority);
    return NextResponse.json({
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
    });
  }

  try {
    const project = await ensureProject(token);
    const openTasks = await listOpenTasks(token, project.id);
    openTasks.sort((a, b) => (b.priority || 1) - (a.priority || 1));
    return NextResponse.json({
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
    });
  } catch (error) {
    return NextResponse.json(
      { ok: false, error: error instanceof Error ? error.message : "Unknown error" },
      { status: 500 },
    );
  }
}
