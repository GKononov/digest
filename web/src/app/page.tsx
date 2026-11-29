import Link from "next/link";
import { getTicketDefs } from "@/lib/todoist";
import sessionsPayload from "@/data/sessions.example.json";
import {
  formatWaitingAge,
  normalizeUrgency,
  sortSessionsByUrgencyThenAge,
  waitingAgeMs,
  waitingAnchorIso,
} from "@/lib/sessionUrgency";

const STATUS_LABEL: Record<string, string> = {
  needs_reply: "Ждёт ответа",
  blocked: "Блокер",
  in_progress: "В работе",
  waiting_external: "Внешнее ожидание",
  done: "Готово",
  unknown: "Неясно",
};

const URGENCY_LABEL: Record<string, string> = {
  high: "высокий",
  medium: "средний",
  low: "низкий",
};

function fmt(iso?: string | null) {
  if (!iso) return "неизвестно";
  try {
    return new Intl.DateTimeFormat("ru-RU", {
      dateStyle: "medium",
      timeStyle: "short",
      timeZone: "Europe/Moscow",
    }).format(new Date(iso));
  } catch {
    return iso;
  }
}

export default function HomePage() {
  const sessions = sortSessionsByUrgencyThenAge(sessionsPayload.sessions);
  const waiting = sessions.filter((s) => s.status === "needs_reply").length;
  const tickets = [...getTicketDefs()].sort((a, b) => b.priority - a.priority).slice(0, 6);

  return (
    <main className="shell">
      <section className="hero">
        <p style={{ margin: 0, color: "var(--muted)", letterSpacing: "0.08em", textTransform: "uppercase", fontSize: 12 }}>
          Live control surface
        </p>
        <h1 className="brand">Agent Watch</h1>
        <p className="lede">
          Один экран по сессиям агентов: где нужен твой ответ, что делать дальше и какие улучшения в бэклоге.
        </p>
        <div className="cta-row">
          <Link className="button button-primary" href="/api/todoist/backlog">
            Открыть бэклог JSON
          </Link>
          <Link className="button button-ghost" href="/api/todoist/sync">
            Sync Todoist
          </Link>
        </div>
      </section>

      <section className="stats">
        <div className="stat">
          <span>Ждут твоего ответа</span>
          <strong>{waiting}</strong>
        </div>
        <div className="stat">
          <span>Сессий в фокусе</span>
          <strong>{sessions.length}</strong>
        </div>
        <div className="stat">
          <span>Тикетов в бэклоге</span>
          <strong>{getTicketDefs().length}</strong>
        </div>
      </section>

      <section className="grid">
        <div className="panel">
          <h2>Сессии</h2>
          <p className="section-copy">Что нужно от тебя и следующий шаг по каждой активной сессии.</p>
          <div className="list">
            {sessions.map((session) => {
              const urgency = normalizeUrgency(session.urgency);
              const age = formatWaitingAge(waitingAgeMs(waitingAnchorIso(session)));
              return (
              <article key={session.id} className="item">
                <div className="item-top">
                  <h3>{session.name}</h3>
                  <span className={`pill pill-${session.status}`}>
                    {STATUS_LABEL[session.status] || session.status}
                  </span>
                </div>
                <div className="meta">
                  <div>
                    <strong>Срочность:</strong> {URGENCY_LABEL[urgency]} · <strong>ждёт</strong> {age}
                  </div>
                  <div>
                    <strong>Нужно от тебя:</strong> {session.needsFromUser}
                  </div>
                  <div>
                    <strong>Дальше:</strong> {session.nextStep}
                  </div>
                  <div>Активность: {fmt(session.lastActivityAt)}</div>
                  {"url" in session && session.url ? (
                    <div>
                      <a href={session.url} target="_blank" rel="noreferrer">
                        Открыть сессию →
                      </a>
                    </div>
                  ) : null}
                </div>
              </article>
              );
            })}
          </div>
        </div>

        <div className="panel">
          <h2>Бэклог улучшений</h2>
          <p className="section-copy">Приоритетные тикеты, которые могут брать агенты.</p>
          <div className="list">
            {tickets.map((ticket) => (
              <article key={ticket.key} className="item">
                <div className="item-top">
                  <h3>
                    [{ticket.key}] {ticket.title}
                  </h3>
                  <span className="priority">P{ticket.priority}</span>
                </div>
                <div className="meta">{ticket.description}</div>
              </article>
            ))}
          </div>
        </div>
      </section>

      <p className="footer-note">
        Данные сессий сейчас из локального примера. После подключения live-feed SwiftBar/Todoist этот же экран покажет боевой статус.
        Обновлено (пример): {fmt(sessionsPayload.updatedAt)} · Europe/Moscow
      </p>
    </main>
  );
}
