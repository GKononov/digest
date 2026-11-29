# Automation policy (PRs → merge → release)

## Allowed (no human click needed once configured)

- Create branches (`cursor/...`)
- Open / update pull requests
- Run CI tests
- Create / update / close tickets (GitHub Issues / Todoist)
- Auto-merge a PR **only when**:
  1. at least one approving review exists, and
  2. CI is green
- Create a GitHub Release after merge to `main`

## Forbidden (must stay blocked)

- Pushing commits directly to `main`
- Force-push / history rewrite (`push --force`, `rebase` onto protected default)
- Deleting the repository
- Deleting releases / tags wholesale as cleanup
- Merging draft PRs
- Merging without approval or with failing CI

## Workflows

| Workflow | File | Role |
| --- | --- | --- |
| CI | `.github/workflows/ci.yml` | Validates Python + web on every PR |
| Auto merge | `.github/workflows/auto-merge.yml` | Merges when approved + CI green |
| Release | `.github/workflows/release.yml` | Cuts a release after merge to `main` |

Coordinator loop:

1. Agent opens PR from `cursor/...` (never pushes to `main`).
2. Human (or designated reviewer) approves.
3. CI goes green.
4. `Auto merge` workflow squash-merges and deletes the head branch.
5. `Release` workflow publishes the next semver patch tag.
6. Coordinator only waits for merge + release — it does not push to `main`.

## One-time GitHub settings (repo admin)

Enable these in the GitHub UI (API token used by agents may lack admin rights):

1. **Settings → General → Pull Requests**
   - ✅ Allow auto-merge (optional; this repo also merges via Actions)
   - ✅ Automatically delete head branches
2. **Settings → Branches → Branch protection rule for `main`**
   - ✅ Require a pull request before merging
   - ✅ Require approvals (1+)
   - ✅ Require status checks to pass → select **Validate**
   - ✅ Do not allow bypassing the above settings
   - ❌ Allow force pushes
   - ❌ Allow deletions
