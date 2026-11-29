#!/usr/bin/env python3
"""
Build SwiftBar feed JSON from session-watchlist.json.

Usage:
  python3 scripts/build_swiftbar_feed.py \
    --watchlist "/path/to/session-watchlist.json" \
    --out "$HOME/Library/Application Support/SwiftBar/session-monitor/sessions.json"
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--watchlist", required=True, help="Path to session-watchlist.json")
    parser.add_argument("--out", required=True, help="Output path for SwiftBar sessions.json")
    args = parser.parse_args()

    watchlist_path = Path(args.watchlist).expanduser()
    out_path = Path(args.out).expanduser()

    watchlist = _load_json(watchlist_path)
    sessions: list[dict[str, Any]] = []

    for bcid in watchlist.get("cloudAgentBcIds", []):
        sessions.append(
            {
                "id": str(bcid),
                "name": f"Cursor: {bcid}",
                "source": "cursor",
                "status": "unknown",
                "urgency": "medium",
                "waitingSince": None,
                "needsFromUser": "Обновится после первого мониторинг-отчёта",
                "nextStep": "Дождаться обновления статуса",
                "lastActivityAt": None,
            }
        )

    for item in watchlist.get("codexSessions", []):
        if not isinstance(item, dict):
            continue
        label = str(item.get("label", "Codex session"))
        sid = str(item.get("urlOrId", label))
        status_text = str(item.get("latestUserProvidedStatus", "")).strip()
        sessions.append(
            {
                "id": sid,
                "name": f"Codex: {label}",
                "source": "codex",
                "status": "needs_reply" if not status_text else "in_progress",
                "urgency": "high" if not status_text else "medium",
                "waitingSince": None if status_text else _now_iso(),
                "needsFromUser": (
                    "Пришли последний ответ агента и текущий блокер"
                    if not status_text
                    else "Пока ничего"
                ),
                "nextStep": (
                    "Обнови latestUserProvidedStatus после следующего ответа Codex"
                    if not status_text
                    else "Проверить следующий контрольный апдейт"
                ),
                "lastActivityAt": None,
            }
        )

    payload = {
        "updatedAt": _now_iso(),
        "sessions": sessions,
    }

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(sessions)} sessions to {out_path}")


if __name__ == "__main__":
    main()
