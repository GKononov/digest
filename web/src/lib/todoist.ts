import tickets from "@/app/api/todoist/improvement_tickets.json";

const API_BASE = "https://api.todoist.com/rest/v2";
export const PROJECT_NAME = "Agent Watch Improvements";

export type TicketDef = {
  key: string;
  title: string;
  priority: number;
  labels: string[];
  description: string;
};

export function getTicketDefs(): TicketDef[] {
  return tickets as TicketDef[];
}

async function todoistFetch(
  token: string,
  method: string,
  path: string,
  body?: Record<string, unknown>,
  query?: Record<string, string>,
) {
  const url = new URL(`${API_BASE}${path}`);
  if (query) {
    for (const [k, v] of Object.entries(query)) url.searchParams.set(k, v);
  }
  const res = await fetch(url, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/json",
      ...(body ? { "Content-Type": "application/json" } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
    cache: "no-store",
  });
  if (!res.ok) {
    // Do not include upstream body in thrown errors (avoids leaking account details to clients).
    throw new Error(`Todoist ${method} ${path}: ${res.status}`);
  }
  if (res.status === 204) return null;
  return res.json();
}

export async function findProject(token: string) {
  const projects = (await todoistFetch(token, "GET", "/projects")) as Array<{
    id: string;
    name: string;
    url?: string;
  }>;
  return projects.find((p) => p.name === PROJECT_NAME) || null;
}

export async function ensureProject(token: string) {
  const existing = await findProject(token);
  if (existing) return existing;
  return (await todoistFetch(token, "POST", "/projects", { name: PROJECT_NAME })) as {
    id: string;
    name: string;
    url?: string;
  };
}

export async function listOpenTasks(token: string, projectId: string) {
  const tasks = (await todoistFetch(token, "GET", "/tasks", undefined, {
    project_id: projectId,
  })) as Array<{
    id: string;
    content: string;
    description?: string;
    priority?: number;
    labels?: string[];
    url?: string;
  }>;
  return tasks || [];
}

export async function syncBacklog(token: string) {
  const project = await ensureProject(token);
  const existing = await listOpenTasks(token, project.id);
  const existingKeys = new Set<string>();
  for (const task of existing) {
    const content = task.content || "";
    if (content.startsWith("[") && content.includes("]")) {
      existingKeys.add(content.slice(1, content.indexOf("]")));
    }
  }

  const created: Array<{ key: string; id: string; content: string; priority: number }> = [];
  const skipped: string[] = [];

  for (const ticket of getTicketDefs()) {
    if (existingKeys.has(ticket.key)) {
      skipped.push(ticket.key);
      continue;
    }
    const task = (await todoistFetch(token, "POST", "/tasks", {
      content: `[${ticket.key}] ${ticket.title}`,
      description: `${ticket.description}\n\nPriority: ${ticket.priority}/4\nLabels: ${ticket.labels.join(", ")}`,
      project_id: project.id,
      labels: ticket.labels,
      priority: ticket.priority,
    })) as { id: string; content: string; priority: number };
    created.push({
      key: ticket.key,
      id: task.id,
      content: task.content,
      priority: task.priority,
    });
  }

  const openTasks = await listOpenTasks(token, project.id);
  openTasks.sort((a, b) => (b.priority || 1) - (a.priority || 1));

  return {
    project: { id: project.id, name: project.name, url: project.url },
    created,
    skipped,
    openTasks: openTasks.map((t) => ({
      id: t.id,
      content: t.content,
      description: t.description || "",
      priority: t.priority || 1,
      labels: t.labels || [],
      url: t.url,
    })),
  };
}
