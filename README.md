# SwiftBar dashboard for coding-agent sessions

This project adds a macOS menu bar dashboard (SwiftBar) for your agent sessions.

## Automation

PR → approve + green CI → auto-merge → release.  
Policy and required GitHub settings: [`docs/AUTOMATION.md`](docs/AUTOMATION.md).

## Todoist backlog for agents

Improvement tickets live in Todoist and are seeded from `todoist/improvement_tickets.json`.

```bash
# create/sync tickets into Todoist project "Agent Watch Improvements"
TODOIST_API_TOKEN=... python3 scripts/todoist_client.py sync

# agent takes the next ticket
TODOIST_API_TOKEN=... python3 scripts/todoist_client.py next
```

See `todoist/AGENT_WORKFLOW.md` for the full agent workflow.

## What it shows

- Menu bar badge: how many sessions are in `needs_reply`
- Dropdown grouped by statuses
- For each session:
  - what is needed from you (`needsFromUser`)
  - next step (`nextStep`)
  - last activity time (`lastActivityAt`)

---

## 1) Install SwiftBar (macOS)

```bash
brew install --cask swiftbar
```

Open SwiftBar once and set plugin folder (example):

```text
~/.swiftbar
```

---

## 2) Install plugin

Copy plugin file and make it executable:

```bash
mkdir -p ~/.swiftbar
cp swiftbar/agent-sessions.1m.py ~/.swiftbar/
chmod +x ~/.swiftbar/agent-sessions.1m.py
```

`1m` in filename means refresh every minute.

---

## 3) Prepare data source for the plugin

The plugin reads this file by default:

```text
~/Library/Application Support/SwiftBar/session-monitor/sessions.json
```

Create initial file from example:

```bash
mkdir -p ~/Library/Application\ Support/SwiftBar/session-monitor
cp swiftbar/sessions.example.json ~/Library/Application\ Support/SwiftBar/session-monitor/sessions.json
```

You should now see the menu bar item (🤖 N).

---

## 4) Connect to your watchlist (`session-watchlist.json`)

If your watchlist is in Cursor Agent Store, generate SwiftBar feed from it:

```bash
python3 scripts/build_swiftbar_feed.py \
  --watchlist "$HOME/path/to/session-watchlist.json" \
  --out "$HOME/Library/Application Support/SwiftBar/session-monitor/sessions.json"
```

Run this command whenever watchlist changes.

---

## 5) Optional: auto-sync every 5 minutes (LaunchAgent)

Create `~/Library/LaunchAgents/com.agent.sessions.sync.plist` and point it to:
- this repo's `scripts/build_swiftbar_feed.py`
- your local watchlist path
- the SwiftBar `sessions.json` output path

Then load it with `launchctl`.

---

## JSON schema expected by plugin

`sessions.json` structure:

```json
{
  "updatedAt": "2026-11-29T13:37:00Z",
  "sessions": [
    {
      "id": "cursor-bc-123",
      "name": "Cursor: backend-fix",
      "source": "cursor",
      "status": "needs_reply",
      "needsFromUser": "Подтверди изменение API",
      "nextStep": "После подтверждения отправить PR",
      "lastActivityAt": "2026-11-29T13:30:00Z",
      "url": "https://cursor.com/agents/bc-123"
    }
  ]
}
```

Supported statuses:

- `needs_reply`
- `blocked`
- `in_progress`
- `waiting_external`
- `done`
- `unknown`

---

## Privacy / what not to commit

Keep these files local and never commit them:

- Your real `session-watchlist.json` with tracked session IDs
- Generated runtime feed file (`~/Library/Application Support/SwiftBar/session-monitor/sessions.json`)
- Any local monitor memory/state files
- Any machine-specific absolute paths containing personal info

This repo includes only code and a sanitized example file (`swiftbar/sessions.example.json`).

