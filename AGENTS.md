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
