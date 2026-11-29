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


def _menu_bar_title(waiting_count: int) -> str:
    icon = "🤖"
    if waiting_count > 0:
        return f"{icon} {waiting_count}"
    return f"{icon} 0"


def _session_line(session: dict[str, Any]) -> str:
    name = str(session.get("name", "Без названия"))
    source = str(session.get("source", "unknown"))
    return f"-- {name} ({source})"


def _session_details(session: dict[str, Any]) -> list[str]:
    needs = str(session.get("needsFromUser", "—"))
    next_step = str(session.get("nextStep", "—"))
    last_activity = _fmt_time(session.get("lastActivityAt"))
    status = str(session.get("status", "unknown"))
    url = session.get("url")

    lines = [
        f"---- Статус: {status}",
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
    for session in sessions:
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
