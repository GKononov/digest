#!/usr/bin/env python3
"""
SwiftBar plugin: Agent Sessions Monitor

Reads session data from JSON file and renders:
- menu bar icon with count of sessions requiring user reply
- grouped list by status
- per-session details: required user action, next step, last activity
"""

from __future__ import annotations

import json
import os
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

DATA_PATH = os.environ.get(
    "SESSION_MONITOR_DATA",
    str(Path.home() / "Library/Application Support/SwiftBar/session-monitor/sessions.json"),
)

STATUS_ORDER = [
    "needs_reply",
    "blocked",
    "in_progress",
    "waiting_external",
    "done",
    "unknown",
]

STATUS_LABELS = {
    "needs_reply": "Ждут твоего ответа",
    "blocked": "Заблокированы",
    "in_progress": "В работе",
    "waiting_external": "Ждут внешнего события",
    "done": "Готово",
    "unknown": "Без статуса",
}


def _read_data(path: str) -> dict[str, Any]:
    file_path = Path(path).expanduser()
    if not file_path.exists():
        return {
            "updatedAt": None,
            "sessions": [],
            "error": f"Файл не найден: {file_path}",
        }

    try:
        payload = json.loads(file_path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        return {
            "updatedAt": None,
            "sessions": [],
            "error": f"Не удалось прочитать JSON: {exc}",
        }

    sessions = payload.get("sessions", [])
    if not isinstance(sessions, list):
        sessions = []

    return {
        "updatedAt": payload.get("updatedAt"),
        "sessions": sessions,
        "error": None,
    }


def _fmt_time(value: str | None) -> str:
    if not value:
        return "неизвестно"
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.strftime("%Y-%m-%d %H:%M")
    except Exception:  # noqa: BLE001
        return value


def _parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except Exception:  # noqa: BLE001
        return None


def _normalize_urgency(value: Any) -> str:
    raw = str(value or "medium").strip().lower()
    return raw if raw in {"low", "medium", "high"} else "medium"


def _urgency_rank(value: Any) -> int:
    return {"high": 3, "medium": 2, "low": 1}[_normalize_urgency(value)]


def _waiting_anchor(session: dict[str, Any]) -> str | None:
    waiting_since = session.get("waitingSince")
    if isinstance(waiting_since, str) and waiting_since.strip():
        return waiting_since
    last_activity = session.get("lastActivityAt")
    if isinstance(last_activity, str) and last_activity.strip():
        return last_activity
    return None


def _waiting_age_label(session: dict[str, Any], now: datetime | None = None) -> str:
    anchor = _parse_dt(_waiting_anchor(session))
    if anchor is None:
        return "неизвестно"
    current = now or datetime.now(tz=anchor.tzinfo)
    if current.tzinfo is None and anchor.tzinfo is not None:
        current = current.replace(tzinfo=anchor.tzinfo)
    delta = current - anchor
    minutes = max(1, int(delta.total_seconds() // 60))
    if minutes < 60:
        return f"{minutes}м"
    hours = minutes // 60
    if hours < 48:
        return f"{hours}ч"
    return f"{hours // 24}д"


def _sort_sessions(sessions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def key(session: dict[str, Any]) -> tuple[int, int, float]:
        needs = 1 if str(session.get("status", "unknown")) == "needs_reply" else 0
        urgency = _urgency_rank(session.get("urgency"))
        anchor = _parse_dt(_waiting_anchor(session))
        age = -anchor.timestamp() if anchor is not None else 0.0
        return (-needs, -urgency, age)

    return sorted(sessions, key=key)


def _menu_bar_title(waiting_count: int) -> str:
    icon = "🤖"
    if waiting_count > 0:
        return f"{icon} {waiting_count}"
    return f"{icon} 0"


def _session_line(session: dict[str, Any]) -> str:
    name = str(session.get("name", "Без названия"))
    source = str(session.get("source", "unknown"))
    urgency = _normalize_urgency(session.get("urgency"))
    age = _waiting_age_label(session)
    if str(session.get("status", "unknown")) == "needs_reply":
        return f"-- {name} ({source}) · {urgency} · ждёт {age}"
    return f"-- {name} ({source})"


def _session_details(session: dict[str, Any]) -> list[str]:
    needs = str(session.get("needsFromUser", "—"))
    next_step = str(session.get("nextStep", "—"))
    last_activity = _fmt_time(session.get("lastActivityAt"))
    status = str(session.get("status", "unknown"))
    urgency = _normalize_urgency(session.get("urgency"))
    age = _waiting_age_label(session)
    url = session.get("url")

    lines = [
        f"---- Статус: {status}",
        f"---- Срочность: {urgency}",
        f"---- Ждёт: {age}",
        f"---- Нужно от тебя: {needs}",
        f"---- Следующий шаг: {next_step}",
        f"---- Последняя активность: {last_activity}",
    ]
    if isinstance(url, str) and url.strip():
        lines.append(f"---- Открыть сессию | href={url}")
    lines.append("---- ---")
    return lines


def main() -> None:
    data = _read_data(DATA_PATH)
    sessions: list[dict[str, Any]] = [
        item for item in data["sessions"] if isinstance(item, dict)
    ]
    waiting_count = sum(
        1 for session in sessions if str(session.get("status", "unknown")) == "needs_reply"
    )

    print(_menu_bar_title(waiting_count))
    print("---")

    if data["error"]:
        print(f"Ошибка: {data['error']}")
        print("---")

    print(f"Сессий всего: {len(sessions)}")
    print(f"Ждут ответа: {waiting_count}")
    print(f"Файл данных: {Path(DATA_PATH).expanduser()}")
    print(f"Обновлено: {_fmt_time(data.get('updatedAt'))}")
    print("---")

    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for session in _sort_sessions(sessions):
        status = str(session.get("status", "unknown"))
        grouped[status if status in STATUS_LABELS else "unknown"].append(session)

    for status in STATUS_ORDER:
        items = grouped.get(status, [])
        if not items:
            continue
        print(f"{STATUS_LABELS[status]} ({len(items)})")
        for session in items:
            print(_session_line(session))
            for detail in _session_details(session):
                print(detail)
        print("---")

    print("Обновить сейчас | refresh=true")
    print(f"Открыть JSON | bash='open' param1='{Path(DATA_PATH).expanduser()}' terminal=false")


if __name__ == "__main__":
    main()
