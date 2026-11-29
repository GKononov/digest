#!/usr/bin/env python3
"""
Coordinator for Agent Watch.

Responsibilities:
- Never push to main / never rewrite history / never delete repo or releases
- Track open PRs and wait for merge
- After merge, verify a release exists (Actions should create it)
- Surface the next backlog ticket for worker agents

Usage:
  python3 scripts/coordinator.py status
  python3 scripts/coordinator.py once
"""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO = "GKononov/digest"
GH = "/exec-daemon/gh"
TICKETS = Path(__file__).resolve().parents[1] / "todoist" / "improvement_tickets.json"


def run(args: list[str]) -> tuple[int, str, str]:
    proc = subprocess.run(args, capture_output=True, text=True)
    return proc.returncode, proc.stdout.strip(), proc.stderr.strip()


def gh_json(args: list[str]) -> Any:
    code, out, err = run([GH, *args, "--json"])
    # fallback: caller passes full argv including --json fields
    raise RuntimeError("use gh() helper")


def gh(args: list[str]) -> Any:
    code, out, err = run([GH, *args])
    if code != 0:
        return {"ok": False, "error": err or out, "args": args}
    if not out:
        return None
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return {"raw": out}


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def open_prs() -> list[dict[str, Any]]:
    data = gh(
        [
            "pr",
            "list",
            "-R",
            REPO,
            "--state",
            "open",
            "--json",
            "number,title,url,headRefName,baseRefName,isDraft,reviewDecision,statusCheckRollup,mergeable",
        ]
    )
    if isinstance(data, dict) and data.get("ok") is False:
        return []
    return data or []


def latest_release() -> dict[str, Any] | None:
    data = gh(["release", "list", "-R", REPO, "--limit", "1", "--json", "tagName,url,createdAt"])
    if isinstance(data, dict) and data.get("ok") is False:
        return None
    if not data:
        return None
    return data[0]


def open_issues() -> list[dict[str, Any]]:
    data = gh(
        [
            "issue",
            "list",
            "-R",
            REPO,
            "--state",
            "open",
            "--limit",
            "20",
            "--json",
            "number,title,url,labels",
        ]
    )
    if isinstance(data, dict) and data.get("ok") is False:
        return []
    return data or []


def next_ticket() -> dict[str, Any] | None:
    issues = open_issues()
    # Prefer AW-* titles; fall back to local JSON order by priority.
    aw = [i for i in issues if str(i.get("title", "")).startswith("[AW-")]
    if aw:
        aw.sort(key=lambda i: i.get("number", 10**9))
        # Prefer higher priority mentioned in local defs
        defs = {t["key"]: t for t in json.loads(TICKETS.read_text(encoding="utf-8"))}
        def score(issue: dict[str, Any]) -> tuple[int, int]:
            title = issue.get("title", "")
            key = title[1 : title.index("]")] if title.startswith("[") and "]" in title else ""
            prio = int(defs.get(key, {}).get("priority", 1))
            return (-prio, int(issue.get("number", 0)))
        aw.sort(key=score)
        top = aw[0]
        return {
            "source": "github-issue",
            "number": top.get("number"),
            "title": top.get("title"),
            "url": top.get("url"),
        }
    tickets = sorted(json.loads(TICKETS.read_text(encoding="utf-8")), key=lambda t: -int(t.get("priority", 1)))
    if not tickets:
        return None
    t = tickets[0]
    return {
        "source": "local-json",
        "key": t["key"],
        "title": f"[{t['key']}] {t['title']}",
        "priority": t["priority"],
    }


def summarize_pr(pr: dict[str, Any]) -> dict[str, Any]:
    checks = pr.get("statusCheckRollup") or []
    pending = 0
    failed = 0
    success = 0
    for c in checks:
        conclusion = (c or {}).get("conclusion")
        status = (c or {}).get("status")
        if status and status != "COMPLETED":
            pending += 1
        elif conclusion in {"FAILURE", "CANCELLED", "TIMED_OUT", "ACTION_REQUIRED"}:
            failed += 1
        elif conclusion in {"SUCCESS", "SKIPPED", "NEUTRAL"}:
            success += 1
        else:
            pending += 1
    return {
        "number": pr.get("number"),
        "title": pr.get("title"),
        "url": pr.get("url"),
        "head": pr.get("headRefName"),
        "base": pr.get("baseRefName"),
        "draft": pr.get("isDraft"),
        "reviewDecision": pr.get("reviewDecision"),
        "mergeable": pr.get("mergeable"),
        "checks": {"success": success, "failed": failed, "pending": pending},
        "waiting_for": (
            "draft"
            if pr.get("isDraft")
            else "approval"
            if pr.get("reviewDecision") != "APPROVED"
            else "ci"
            if failed or pending
            else "auto-merge"
        ),
    }


def status_report() -> dict[str, Any]:
    prs = [summarize_pr(p) for p in open_prs()]
    release = latest_release()
    ticket = next_ticket()
    return {
        "ok": True,
        "role": "coordinator",
        "at": now(),
        "repo": REPO,
        "policy": {
            "allow": ["branches", "prs", "ci", "tickets", "auto-merge-on-approve+ci", "release-after-merge"],
            "deny": ["push-to-main", "force-push", "delete-repo", "delete-releases", "history-rewrite"],
        },
        "open_prs": prs,
        "latest_release": release,
        "next_ticket_for_workers": ticket,
        "coordinator_action": (
            "waiting_for_pr"
            if not prs
            else "waiting_for_merge"
            if any(p["waiting_for"] in {"approval", "ci", "auto-merge", "draft"} for p in prs)
            else "idle"
        ),
        "notes": [
            "Coordinator never pushes to main.",
            "After approve + green CI, GitHub Actions auto-merges.",
            "Release workflow runs on merge to main.",
        ],
    }


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else "status"
    if cmd in {"status", "once"}:
        print(json.dumps(status_report(), ensure_ascii=False, indent=2))
        return 0
    print("Usage: python3 scripts/coordinator.py status|once", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
