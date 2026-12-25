# AGENTS.md

Instructions for agents that work in this repository. `CLAUDE.md` imports this file.

The repo is one marketplace, `schovi-workflows`, for Claude Code and Codex. It has five plugins under `plugins/`: `schovi`, `homebrew`, `pencil`, `tandem`, and `codex`. [README.md](README.md) lists the skills and agents. Each `SKILL.md` and `AGENT.md` owns its own behavior, so do not repeat it here.

Do not rename the marketplace or a plugin. Installed setups refer to those names.

## Layout

| Artifact | Claude Code | Codex |
|---|---|---|
| Marketplace | `.claude-plugin/marketplace.json` | `.agents/plugins/marketplace.json` |
| Manifest | `plugins/<name>/.claude-plugin/plugin.json` | `plugins/<name>/.codex-plugin/plugin.json` |
| Skills | `plugins/<name>/skills/<skill>/SKILL.md` | same files |
| Agents | `plugins/<name>/agents/<agent>/AGENT.md` | generated `agent.toml` next to it |
| MCP servers | `mcpServers` in `plugin.json` | `plugins/<name>/codex.mcp.json`, named in `plugin.json` |

References that several skills share live in `plugins/<name>/references/`.

## Keep both runtimes in sync

- **Exception:** the `codex` plugin is Claude-only. It has no Codex manifest, marketplace entry, or agent twin
- **Version bump: three places.** Both `plugin.json` files, and the plugin's entry in `.claude-plugin/marketplace.json`. The Codex marketplace has no version field. For `codex`, two places
- **Descriptions** in the same three places must match what the plugin does
- **Skills serve both runtimes.** The `Agent` tool, `subagent_type`, and `/<plugin>:<skill>` are Claude syntax. A step that uses a subagent needs an inline path for Codex, where a skill runs as `use $<skill>`
- **In the same change:** update `README.md` when you add, remove, or rename a plugin, skill, or agent. Add a `CHANGELOG.md` entry for each version

## Agents

- **Spawn by the three-part name:** `schovi:jira-analyzer:jira-analyzer`. The two-part `schovi:jira-analyzer` fails
- **Never edit `agent.toml`.** `scripts/sync-codex-agents.py` generates it from `AGENT.md`
- **Without `--check` the script also writes symlinks into `~/.codex/agents/`** that point at the checkout it runs from. Run it that way only from the permanent checkout, not from a worktree
- **Set `model:` in every `AGENT.md`.** The default inherits the session model, which is too expensive for a fetch. Use `haiku` for passthrough and `sonnet` for condensing
- **The description states the contract:** input, output, and token limit. Callers choose an agent by it
- Use an agent only for a payload that is large or mostly noise. Otherwise read it inline

## Writing skills

- The description says when to trigger and when to skip. The body says how
- State the contract and the judgment calls. No self-check lists, NEVER/ALWAYS blocks, banners, or a message template for each error
- **No hardcoded host, tenant, project key, or account.** Use placeholders (`PROJ-123`, `https://<site>.atlassian.net`, `owner/repo#123`). Resolve real ones at runtime as in [sources.md](plugins/schovi/references/sources.md)
- An unavailable integration must not block a skill. Give it a fallback
- Text that a skill posts for other people follows [writing.md](plugins/schovi/references/writing.md)

## Branches and parallel agents

Several agents can work in this checkout at the same time, and the repo is used on more than one Mac. Work never stays on one computer: **a task is done only when its commits are on GitHub.**

### Start from the current code

Run `git fetch origin` before the first edit, also when you continue an older branch. Then:

| Where | Command |
|---|---|
| `main` in the shared checkout | `git merge --ff-only origin/main`. If it diverged: `git pull --rebase` |
| New branch | See [Choose where to work](#choose-where-to-work) |
| Existing branch | `git pull --rebase` if it is on GitHub, then `git rebase origin/main` |

- Rebase a branch again before its last push. If `main` brought changes to what you touched, rerun the checks for it.
- A branch stacked on another branch rebases onto that one.
- If another agent's uncommitted files block a rebase in the shared checkout, wait and retry. Never stash them.

### Choose where to work

Decide before the first edit. T3 does not copy uncommitted edits into a new worktree for a thread or a child agent, so do not count on it for a handoff.

| Work | Where |
|---|---|
| Small, low-risk change | The shared checkout, on `main` |
| Bigger, risky, or unfinished work in a T3 thread | `t3_worktree_handoff` with `baseRef` `origin/main` and `startFromOrigin: true`. Call it last in the turn: the thread continues in the worktree on its next turn |
| Child agents that edit code in parallel | `delegate_task` with `isolation: "worktree"`. It starts from your commit, so get the current code first |
| A new thread the user asked for | `t3_thread_launch` with a `worktree` workspace strategy |
| Outside T3 | `git worktree add --no-track ../claude-schovi-<topic> -b <branch> origin/main` |

- In a T3 thread, never run `git worktree add` by hand. T3 cannot see that worktree. If the thread already has its own worktree, stay in it.
- **Finish a branch:** rebase it, run the checks, then `git push origin HEAD:main`. Skip this when the task uses a pull request.
- **Clean up:** when the branch is on `main` and `git status` in its worktree is clean, remove the worktree without `--force`, then delete the branch here and on GitHub. Remove only worktrees your task created. If this thread runs in the worktree, tell the user it is safe to remove instead.

### Push every commit

Commit each finished piece once its checks pass, and push it right after, without asking. People install the plugins from this repo, so push `main` only after [Validation](#validation) passes.

- **`main`:** `git push origin main`. If GitHub rejects it, get the current code as above and push again. Never force-push `main`.
- **Other branch:** `git push -u --force-with-lease --force-if-includes origin <branch>`. If GitHub rejects it, another Mac pushed: run `git pull --rebase` first. Never use `--force`.
- **Unfinished work:** commit it on its branch with a subject that starts with `WIP:` and push it. Work that can outlast the session belongs on a branch, not on `main`.
- **Before the final answer:** `git status -sb` shows no `ahead` and none of your files. If a push fails, say so first in the answer.

### Work next to other agents

- A separate branch only in its own worktree. Never run `git checkout` or `git switch` in the shared checkout.
- In the shared checkout, stage and commit only your own paths. No `git add -A`, `git stash`, or `git reset`. Check `git diff --cached` for other agents' hunks.
- Expect HEAD to move between your commits. Read `git status` before each commit.

## Validation

```bash
for f in .claude-plugin/marketplace.json .agents/plugins/marketplace.json plugins/*/.c*-plugin/plugin.json; do
  python3 -m json.tool "$f" >/dev/null || echo "invalid: $f"
done
claude plugin validate .
python3 scripts/sync-codex-agents.py --check
/usr/bin/python3 plugins/tandem/server/test_tandem.py   # after a change in plugins/tandem/server, on the oldest supported Python
```

Installed plugins run from a cached copy, not from this checkout. See [Update](README.md#update).
