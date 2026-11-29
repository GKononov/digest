import { getTicketDefs } from "@/lib/todoist";

export default function HomePage() {
  const tickets = getTicketDefs().sort((a, b) => b.priority - a.priority);

  return (
    <main style={{ maxWidth: 900, margin: "40px auto", padding: "0 20px", fontFamily: "ui-sans-serif, system-ui" }}>
      <h1 style={{ fontSize: 28, marginBottom: 8 }}>Agent Watch · Todoist Sync</h1>
      <p style={{ color: "#555", marginBottom: 24 }}>
        Syncs the product improvement backlog into Todoist project{" "}
        <strong>Agent Watch Improvements</strong>.
      </p>

      <div style={{ display: "flex", gap: 12, marginBottom: 28 }}>
        <a
          href="/api/todoist/sync"
          style={{
            background: "#111",
            color: "#fff",
            padding: "10px 14px",
            borderRadius: 8,
            textDecoration: "none",
          }}
        >
          Sync backlog now
        </a>
        <a
          href="/api/todoist/backlog"
          style={{
            background: "#eee",
            color: "#111",
            padding: "10px 14px",
            borderRadius: 8,
            textDecoration: "none",
          }}
        >
          View backlog JSON
        </a>
      </div>

      <h2 style={{ fontSize: 18, marginBottom: 12 }}>Tickets to sync (with priorities)</h2>
      <ol style={{ paddingLeft: 20, lineHeight: 1.5 }}>
        {tickets.map((t) => (
          <li key={t.key} style={{ marginBottom: 10 }}>
            <strong>
              [{t.key}] {t.title}
            </strong>{" "}
            · priority {t.priority}/4
            <div style={{ color: "#666", fontSize: 14 }}>{t.description}</div>
          </li>
        ))}
      </ol>
    </main>
  );
}
