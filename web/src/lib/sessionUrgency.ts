export type Urgency = "low" | "medium" | "high";

const URGENCY_RANK: Record<Urgency, number> = {
  high: 3,
  medium: 2,
  low: 1,
};

export function normalizeUrgency(value: unknown): Urgency {
  if (value === "high" || value === "medium" || value === "low") return value;
  return "medium";
}

export function waitingAnchorIso(session: {
  waitingSince?: string | null;
  lastActivityAt?: string | null;
}): string | null {
  return session.waitingSince || session.lastActivityAt || null;
}

export function waitingAgeMs(anchorIso: string | null, now = Date.now()): number | null {
  if (!anchorIso) return null;
  const t = Date.parse(anchorIso);
  if (Number.isNaN(t)) return null;
  return Math.max(0, now - t);
}

export function formatWaitingAge(ms: number | null): string {
  if (ms == null) return "неизвестно";
  const minutes = Math.floor(ms / 60000);
  if (minutes < 60) return `${Math.max(1, minutes)}м`;
  const hours = Math.floor(minutes / 60);
  if (hours < 48) return `${hours}ч`;
  const days = Math.floor(hours / 24);
  return `${days}д`;
}

export function sortSessionsByUrgencyThenAge<
  T extends {
    status?: string;
    urgency?: string;
    waitingSince?: string | null;
    lastActivityAt?: string | null;
  },
>(sessions: T[], now = Date.now()): T[] {
  return [...sessions].sort((a, b) => {
    const aNeeds = a.status === "needs_reply" ? 1 : 0;
    const bNeeds = b.status === "needs_reply" ? 1 : 0;
    if (aNeeds !== bNeeds) return bNeeds - aNeeds;
    const ua = URGENCY_RANK[normalizeUrgency(a.urgency)];
    const ub = URGENCY_RANK[normalizeUrgency(b.urgency)];
    if (ua !== ub) return ub - ua;
    const ageA = waitingAgeMs(waitingAnchorIso(a), now) ?? -1;
    const ageB = waitingAgeMs(waitingAnchorIso(b), now) ?? -1;
    return ageB - ageA;
  });
}
