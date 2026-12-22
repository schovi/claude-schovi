# Schovi Workflows

Personal workflow plugins for Claude Code and Codex, in one marketplace.

| Plugin | Purpose | Runtimes |
|---|---|---|
| `schovi` | Publish, review, and debug: the everyday PR workflow | Claude Code, Codex |
| `homebrew` | GitHub releases for Homebrew-distributed repos. Install only where it applies | Claude Code, Codex |
| `pencil` | Design in pen.dev `.pen` files. Carries the pencil MCP server, so [enable it per repo](#pencil-per-repo) | Claude Code, Codex |
| `tandem` | Claude Code and Codex run each other as subagents. See [Tandem](#tandem) | Claude Code, Codex |
| `codex` | Delegate tasks to Codex subagents. See its [README](plugins/codex/README.md) | Claude Code |

## Skills

| Claude Code | What it does |
|---|---|
| `/schovi:publish [source]` | Commits, pushes, and creates or updates a draft PR with a written description |
| `/schovi:review [target] [--with <model>]` | Reviews a PR, ticket, URL, branch, or file. `--with` adds a second reviewer from the other model family, through T3 Code or `tandem` |
| `/schovi:feedback [PR] [--auto]` | Posts review comments to a PR, or replies to reviewers on your own PR |
| `/schovi:address [PR...] [--auto]` | For one PR, several, or a stack: works through open review threads and failing CI: fixes, pushes, replies, resolves |
| `/schovi:debug <problem>` | Finds the root cause and proposes a fix |
| `/homebrew:release` | Cuts a CI-gated SemVer release and verifies it |
| `/pencil:design` | Draws and updates boards in the repo's `.pen` file, and keeps them in step with the code |
| `/codex:delegate` | Runs a self-contained task on a Codex subagent |

`feedback` and `address` ask before they act, unless you pass `--auto`. In Codex, use `use $publish`, `use $review`, and so on.

## Agents

Skills spawn these to keep large payloads out of the main context.

| Agent | What it does |
|---|---|
| `jira-analyzer` | Condenses a Jira issue |
| `gh-pr-reviewer` | Fetches a GitHub PR with its diff, reviews, and CI |
| `datadog-analyzer` | Condenses Datadog logs, metrics, and traces |
| `codex-runner` | Runs one Codex delegation as a native subagent |

## Install

You need the `gh` CLI, signed in. Jira and Datadog sources need their MCP servers. The `codex` plugin needs the `codex` CLI, signed in.

### Claude Code

```bash
claude plugin marketplace add schovi/claude-schovi
claude plugin install schovi@schovi-workflows
claude plugin install homebrew@schovi-workflows   # optional
claude plugin install codex@schovi-workflows      # optional
```

### Codex

```bash
codex plugin marketplace add schovi/claude-schovi
codex plugin add schovi@schovi-workflows
```

Codex plugins cannot register agents. To add them, clone this repo and run `python3 scripts/sync-codex-agents.py`. It links them into `~/.codex/agents/`. Without them, the skills fetch inline.

### Pencil, per repo

The plugin starts the MCP server from `/Applications/Pen.app` (Apple Silicon). Enable it only in repos with a `.pen` file.

1. **Pen app:** turn off the Claude Code CLI and Codex CLI integrations. Otherwise Pen registers its MCP server globally on every launch.
2. **Claude Code**, in the repo. This writes `.claude/settings.json`, so commit it. Use `--scope local` in a repo you share with people who do not use this marketplace.

   ```bash
   claude plugin install pencil@schovi-workflows --scope project
   ```

3. **Codex**, once per Mac. Run `codex plugin add pencil@schovi-workflows`. It enables the plugin everywhere, so set `enabled = false` under `[plugins."pencil@schovi-workflows"]` in `~/.codex/config.toml`.
4. **Codex**, in the repo. Commit this as `.codex/config.toml`. Codex reads it only in a trusted project.

   ```toml
   [plugins."pencil@schovi-workflows"]
   enabled = true
   ```

### Tandem

A local MCP server that starts the other agent through its own CLI and login. It needs macOS and both CLIs, signed in.

| Tool | What it does |
|---|---|
| `start` | Gives a task to the other agent in a new session. Waits for the answer, or returns a task ID with `background` |
| `send` | Sends a follow-up to a finished task |
| `wait` | Waits for one or more tasks |
| `read` | Returns the answer, or the whole conversation |
| `status` | Lists the newest model of each family with its efforts, usage limits, and recent tasks |
| `stop` | Stops a running task |

- **File access:** read-only by default. With `write`, a task can change files in its directory, but not `.git`. Codex uses its own sandbox, and Claude runs in the macOS sandbox. A Claude task can still use the network and your connectors
- **Usage limits:** the server warns when an agent has used at least 75% of a limit and is ahead of the time passed, or has used 95%
- **Tasks** run detached and stay in `~/.local/state/tandem`, with prompts and output. Delete that folder to clear them
- **No loops:** a started agent gets no tandem tools

If you start a CLI through your own script, set `TANDEM_CLAUDE` or `TANDEM_CODEX` to its absolute path. Tasks then run through it.
The script must pass its arguments on and `exec` the CLI. `TANDEM_CHILD` is set in a task.

To load it only in some sessions, install it, set it to disabled in the user settings of both CLIs, and enable it per launch:

```bash
claude --settings '{"enabledPlugins":{"tandem@schovi-workflows":true}}'
codex --no-daemon -c plugins.tandem@schovi-workflows.enabled=true
```

### Update

```bash
claude plugin marketplace update schovi-workflows
claude plugin update schovi@schovi-workflows      # then restart Claude Code
codex plugin marketplace upgrade schovi-workflows
```

## Development

Contributor rules are in [AGENTS.md](AGENTS.md). Version history is in [CHANGELOG.md](CHANGELOG.md).

## License

MIT, David Schovanec
