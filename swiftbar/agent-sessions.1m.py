#!/usr/bin/env python3
import json, os
from collections import defaultdict
from datetime import datetime
from pathlib import Path

DATA = Path(os.environ.get(
    "SESSION_MONITOR_DATA",
    str(Path.home() / "Library/Application Support/SwiftBar/session-monitor/sessions.json"),
)).expanduser()

LABELS = {
    "needs_reply": "Ждут твоего ответа",
    "blocked": "Заблокированы",
    "in_progress": "В работе",
    "waiting_external": "Ждут внешнего события",
    "done": "Готово",
    "unknown": "Без статуса",
}
ORDER = list(LABELS)

def fmt(v):
    if not v:
        return "неизвестно"
    try:
        return datetime.fromisoformat(v.replace("Z", "+00:00")).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return str(v)

payload = {"sessions": [], "updatedAt": None, "error": None}
if not DATA.exists():
    payload["error"] = f"Файл не найден: {DATA}"
else:
    try:
        payload.update(json.loads(DATA.read_text(encoding="utf-8")))
    except Exception as e:
        payload["error"] = f"Не удалось прочитать JSON: {e}"

sessions = [s for s in payload.get("sessions", []) if isinstance(s, dict)]
waiting = sum(1 for s in sessions if s.get("status") == "needs_reply")
print(f"🤖 {waiting}")
print("---")
if payload.get("error"):
    print(f"Ошибка: {payload['error']}")
    print("---")
print(f"Сессий всего: {len(sessions)}")
print(f"Ждут ответа: {waiting}")
print(f"Файл данных: {DATA}")
print(f"Обновлено: {fmt(payload.get('updatedAt'))}")
print("---")

grouped = defaultdict(list)
for s in sessions:
    st = s.get("status", "unknown")
    grouped[st if st in LABELS else "unknown"].append(s)

for st in ORDER:
    items = grouped.get(st, [])
    if not items:
        continue
    print(f"{LABELS[st]} ({len(items)})")
    for s in items:
        print(f"-- {s.get('name', 'Без названия')} ({s.get('source', 'unknown')})")
        print(f"---- Статус: {s.get('status', 'unknown')}")
        print(f"---- Нужно от тебя: {s.get('needsFromUser', '—')}")
        print(f"---- Следующий шаг: {s.get('nextStep', '—')}")
        print(f"---- Последняя активность: {fmt(s.get('lastActivityAt'))}")
        if s.get("url"):
            print(f"---- Открыть сессию | href={s['url']}")
        print("---- ---")
    print("---")

print("Обновить сейчас | refresh=true")
print(f"Открыть JSON | bash='open' param1='{DATA}' terminal=false")
