"use client";

import { useState } from "react";

export function SyncTodoistButton() {
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  async function onClick() {
    setBusy(true);
    setMessage(null);
    try {
      const res = await fetch("/api/todoist/sync", {
        method: "POST",
        headers: {
          "content-type": "application/json",
          "x-requested-with": "agent-watch",
        },
        credentials: "same-origin",
      });
      const data = (await res.json()) as { ok?: boolean; error?: string; created?: unknown[] };
      if (!res.ok || !data.ok) {
        setMessage(data.error || "Sync failed");
      } else {
        setMessage(`Synced (${Array.isArray(data.created) ? data.created.length : 0} created)`);
      }
    } catch {
      setMessage("Sync failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: 10 }}>
      <button className="button button-ghost" type="button" onClick={onClick} disabled={busy}>
        {busy ? "Syncing…" : "Sync Todoist"}
      </button>
      {message ? <span style={{ color: "var(--muted)", fontSize: 14 }}>{message}</span> : null}
    </span>
  );
}
