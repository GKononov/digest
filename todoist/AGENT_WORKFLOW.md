# Todoist workflow for coding agents

Agents take product-improvement work from Todoist project **Agent Watch Improvements**.

## Commands

Sync / create missing tickets from `todoist/improvement_tickets.json`:

```bash
TODOIST_API_TOKEN=... python3 scripts/todoist_client.py sync
```

Claim the next highest-priority open ticket:

```bash
TODOIST_API_TOKEN=... python3 scripts/todoist_client.py next
```

Close a finished ticket:

```bash
TODOIST_API_TOKEN=... python3 scripts/todoist_client.py close <task_id>
```

Without a token (local mock):

```bash
python3 scripts/todoist_client.py next --mock
```

## Agent rules

1. Always call `next` before starting improvement work.
2. Work on exactly one Todoist ticket at a time.
3. Keep changes scoped to that ticket.
4. After merge-ready work, close the Todoist task.
5. Never commit `TODOIST_API_TOKEN` or personal Todoist data dumps.
