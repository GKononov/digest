#!/usr/bin/env python3
"""Minimal Todoist REST API helper for Agent Watch tickets."""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

API_BASE = "https://api.todoist.com/rest/v2"
DEFAULT_PROJECT_NAME = "Agent Watch Improvements"
TICKETS_PATH = Path(__file__).resolve().parents[1] / "todoist" / "improvement_tickets.json"


class TodoistError(RuntimeError):
    pass


def get_token() -> str | None:
    token = os.environ.get("TODOIST_API_TOKEN", "").strip()
    return token or None


def _request(
    method: str,
    path: str,
    token: str,
    payload: dict[str, Any] | None = None,
    query: dict[str, str] | None = None,
) -> Any:
    url = f"{API_BASE}{path}"
    if query:
        url = f"{url}?{urllib.parse.urlencode(query)}"
    data = None
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/json",
    }
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            body = resp.read().decode("utf-8")
            if not body:
                return None
            return json.loads(body)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise TodoistError(f"Todoist API {method} {path} failed: {exc.code} {detail}") from exc
    except urllib.error.URLError as exc:
        raise TodoistError(f"Todoist API network error: {exc}") from exc


def load_ticket_defs() -> list[dict[str, Any]]:
    return json.loads(TICKETS_PATH.read_text(encoding="utf-8"))


def ensure_project(token: str, name: str = DEFAULT_PROJECT_NAME) -> dict[str, Any]:
    projects = _request("GET", "/projects", token)
    for project in projects:
        if project.get("name") == name:
            return project
    return _request("POST", "/projects", token, {"name": name})


def list_tasks(token: str, project_id: str) -> list[dict[str, Any]]:
    tasks = _request("GET", "/tasks", token, query={"project_id": str(project_id)})
    return tasks or []


def create_task(token: str, project_id: str, ticket: dict[str, Any]) -> dict[str, Any]:
    content = f"[{ticket['key']}] {ticket['title']}"
    description = ticket.get("description", "")
    labels = ticket.get("labels", [])
    priority = int(ticket.get("priority", 1))
    return _request(
        "POST",
        "/tasks",
        token,
        {
            "content": content,
            "description": description,
            "project_id": project_id,
            "labels": labels,
            "priority": priority,
        },
    )


def sync_tickets(token: str, project_name: str = DEFAULT_PROJECT_NAME) -> dict[str, Any]:
    project = ensure_project(token, project_name)
    existing = list_tasks(token, project["id"])
    existing_keys = set()
    for task in existing:
        content = str(task.get("content", ""))
        if content.startswith("[") and "]" in content:
            existing_keys.add(content[1 : content.index("]")])

    created = []
    skipped = []
    for ticket in load_ticket_defs():
        key = ticket["key"]
        if key in existing_keys:
            skipped.append(key)
            continue
        created.append(create_task(token, project["id"], ticket))

    return {
        "project": {"id": project["id"], "name": project["name"], "url": project.get("url")},
        "created": len(created),
        "skipped": skipped,
        "open_tasks": len([t for t in existing if not t.get("is_completed")]) + len(created),
    }


def next_open_ticket(token: str, project_name: str = DEFAULT_PROJECT_NAME) -> dict[str, Any] | None:
    project = ensure_project(token, project_name)
    tasks = [t for t in list_tasks(token, project["id"]) if not t.get("checked")]
    if not tasks:
        return None
    # Todoist priority: 4=urgent ... 1=normal
    tasks.sort(key=lambda t: (-int(t.get("priority", 1)), str(t.get("created_at", ""))))
    task = tasks[0]
    return {
        "id": task.get("id"),
        "content": task.get("content"),
        "description": task.get("description"),
        "priority": task.get("priority"),
        "labels": task.get("labels", []),
        "url": task.get("url"),
        "project_id": project["id"],
        "project_name": project["name"],
    }


def close_task(token: str, task_id: str) -> None:
    _request("POST", f"/tasks/{task_id}/close", token)


def mock_next_ticket() -> dict[str, Any]:
    tickets = load_ticket_defs()
    ticket = sorted(tickets, key=lambda t: (-int(t.get("priority", 1)), t["key"]))[0]
    return {
        "id": f"mock-{ticket['key']}",
        "content": f"[{ticket['key']}] {ticket['title']}",
        "description": ticket.get("description"),
        "priority": ticket.get("priority"),
        "labels": ticket.get("labels", []),
        "url": None,
        "project_id": "mock",
        "project_name": DEFAULT_PROJECT_NAME,
        "mock": True,
    }


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[1] in {"-h", "--help"}:
        print(
            "Usage:\n"
            "  TODOIST_API_TOKEN=... python3 scripts/todoist_client.py sync\n"
            "  TODOIST_API_TOKEN=... python3 scripts/todoist_client.py next\n"
            "  TODOIST_API_TOKEN=... python3 scripts/todoist_client.py close <task_id>\n"
            "  python3 scripts/todoist_client.py next --mock"
        )
        return 0

    cmd = argv[1]
    token = get_token()
    use_mock = "--mock" in argv or token is None

    try:
        if cmd == "sync":
            if token is None:
                print(json.dumps({"ok": False, "error": "TODOIST_API_TOKEN missing", "mock": True}, ensure_ascii=False, indent=2))
                return 2
            result = sync_tickets(token)
            print(json.dumps({"ok": True, **result}, ensure_ascii=False, indent=2))
            return 0

        if cmd == "next":
            if use_mock and token is None:
                print(json.dumps({"ok": True, "ticket": mock_next_ticket()}, ensure_ascii=False, indent=2))
                return 0
            assert token is not None
            ticket = next_open_ticket(token)
            print(json.dumps({"ok": True, "ticket": ticket}, ensure_ascii=False, indent=2))
            return 0

        if cmd == "close":
            if len(argv) < 3:
                print("close requires task_id", file=sys.stderr)
                return 2
            if token is None:
                print(json.dumps({"ok": False, "error": "TODOIST_API_TOKEN missing"}, ensure_ascii=False, indent=2))
                return 2
            close_task(token, argv[2])
            print(json.dumps({"ok": True, "closed": argv[2]}, ensure_ascii=False, indent=2))
            return 0

        print(f"Unknown command: {cmd}", file=sys.stderr)
        return 2
    except TodoistError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
