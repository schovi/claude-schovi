# Schovi Workflows

Personal workflow plugins for Claude Code and Codex. One repo, three plugins, both runtimes install from the same local marketplace.

## Plugins

| Plugin | Purpose |
|--------|---------|
| `schovi` | Everyday engineering workflows: PR publishing, code review, debugging, Jira/GitHub/Datadog context detection |
| `homebrew` | CI-gated GitHub release workflow for Homebrew-distributed repos. Install only where it applies |
| `codex` | Claude Code only. Delegate self-contained tasks to Codex subagents: a bundled `codex-delegate.sh` wrapper hides the event stream and returns only the final message plus a resumable session id. Routing guidance in [plugins/codex/docs/delegation.md](plugins/codex/docs/delegation.md), meant to be copied into your `~/.claude/CLAUDE.md`. Overview: [plugins/codex/README.md](plugins/codex/README.md) |

## Tools

### Skills

| Skill | Plugin | Invocation | What it does |
|-------|--------|------------|--------------|
| `publish` | schovi | `/schovi:publish` or "create a PR" | Auto-commits, pushes, warns on oversized or mixed-concern diffs, and creates/updates a GitHub PR with a decision-first description and a changed-lines breakdown by category, sourced from a ticket key, GitHub reference, any source URL, a local spec, or the commits. Stacked branches target their `gh stack` parent |
| `review` | schovi | `/schovi:review #123` | Structured code review of PRs, tracker tickets, any source URL, branches, or local files |
| `feedback` | schovi | `/schovi:feedback #123 [--auto]` | Posts feedback to a PR both ways: as reviewer (inline + general comments, optional verdict, your own comments kept apart from 🤖 AI-drafted ones) or as author replying to change-request threads with what you changed; previews before posting (skip with `--auto`) |
| `address` | schovi | `/schovi:address #123 [--auto]` | Drives an open PR to green: triages every unresolved review thread (fix, decline with evidence, or defer to a human) and every failing CI job, implements on approval (or unattended with `--auto`), pushes via `/schovi:publish`, then replies with what changed or why not and resolves each thread it addressed |
| `debug` | schovi | `/schovi:debug PROJ-123` | Root cause analysis with fix proposal from a ticket, GitHub, an observability or any other source URL, or error text |
| `jira-auto-detector` | schovi | automatic | Fetches condensed Jira context when issues (`PROJ-123`, browse URLs) are mentioned |
| `datadog-auto-detector` | schovi | automatic | Fetches condensed Datadog context when observability resources are mentioned |
| `gh-pr-auto-detector` | schovi | automatic | Fetches condensed PR context when GitHub PRs are mentioned |
| `release` | homebrew | `/homebrew:release` only | Cuts a CI-gated SemVer release: green-main gate, release notes, an approval gate before the tag push, tagging, optional GoReleaser, verification, then a follow-up docs-sync PR for the user to verify |
| `delegate` | codex | `/codex:delegate` | Runs a self-contained task on a Codex subagent (model picked by role from the live Codex catalog), returning only the final message plus a resumable session id and full-log path for follow-ups |

In Codex, invoke skills as `use $publish`, `use $review`, `use $feedback`, `use $debug`, `use $release`, etc.

### Subagents (schovi)

Fetch external data in isolated context windows and return condensed summaries, keeping the main context clean (75-95% token savings).

Available in both runtimes: Claude Code registers them from the plugin; Codex uses generated `agent.toml` twins symlinked into `~/.codex/agents/` — run `python3 scripts/sync-codex-agents.py` once after install and after agent changes.

Each agent is pinned to the cheapest tier that does its job (Claude only; Codex twins inherit the session model).

| Agent | Model | What it does |
|-------|-------|--------------|
| `jira-analyzer` | sonnet | Jira issue → ~1k token summary |
| `gh-pr-reviewer` | haiku | GitHub PR (diff, reviews, CI) → max 15k token summary |
| `datadog-analyzer` | sonnet | Datadog logs/traces/metrics → ~1.2k token summary |

### Subagents (codex)

| Agent | Model | What it does |
|-------|-------|--------------|
| `codex-runner` | haiku | Runs one `codex-delegate.sh` call as a native subagent: enforces contract markers, resumes the codex session at most twice (print-only deltas), returns the final message verbatim under a verdict line. For workflows, batch orchestration, and parallel fan-out; direct script calls stay the default |

## Installation

### Claude Code

```bash
/plugin marketplace add ~/work/claude-schovi
/plugin install schovi@schovi-workflows
/plugin install homebrew@schovi-workflows   # only in Homebrew-distributed repos
/plugin install codex@schovi-workflows      # requires the codex CLI (codex login)
```

Requires: `gh` CLI authenticated; Jira MCP server for Jira features; Datadog MCP server (optional) for observability features.

### Codex

```bash
codex plugin marketplace add /Users/schovi/work/claude-schovi
python3 scripts/sync-codex-agents.py   # register plugin subagents globally for Codex
```

Enable manually if not prompted:

```toml
# ~/.codex/config.toml
[plugins."schovi@schovi-workflows"]
enabled = true
```

## Development

Edit files under `plugins/`; changes take effect immediately, no build step.

Repo rules (dual-runtime sync, validation, conventions) live in [AGENTS.md](AGENTS.md). Version history in [CHANGELOG.md](CHANGELOG.md).

## License

MIT — David Schovanec
