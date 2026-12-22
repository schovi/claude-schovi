# Changelog

All notable changes to the Schovi Workflow Plugin will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## pencil [1.1.1] - 2026-12-22

### Changed
- `design` closes the file in Pen even when the repo's own steps end at "save" or "commit"
- `design` finds a board index that `AGENTS.md` names, not only `PEN.md` or `README.md`
- `design` checks detail with `TakeScreenshot([id], "detail")`, because the default screenshot fits into 400 px

## tandem [1.2.0] - 2026-12-22

### Removed
- `second-opinion` skill. `/schovi:review --with <model>` replaces it, and also covers T3 Code

## schovi [2.2.0] - 2026-12-22

### Added
- `review --with <model>` adds a second reviewer from the other model family. It uses T3's delegation tools in T3 Code and `tandem` in a terminal
- `address` handles several related PRs or a `gh stack` in one run

### Changed
- `publish` uses the base of an existing PR when it updates one
- `publish` commits only the changes that belong to the work, keeps titles under 72 characters, and writes decisions as `decision: why`

## tandem [1.1.0] - 2026-12-22

### Added
- `TANDEM_CLAUDE` and `TANDEM_CODEX` name a script that starts the CLI, so a task gets the same setup as a normal session

### Changed
- Claude Code sees only Codex, and Codex sees only Claude: the instructions and `start` name the other agent and list its models and efforts
- `start` needs no `agent` when the client is Claude Code or Codex
- A Claude task uses the claude.ai connectors that a normal session has, instead of none

## tandem [1.0.0] - 2026-12-22

### Added
- New plugin for Claude Code and Codex: an MCP server with `start`, `send`, `wait`, `read`, `status`, and `stop`, so each agent can run the other as a subagent
- `second-opinion` skill: a code review from the other model family

## schovi [2.1.0] - 2026-12-22

### Changed
- `review` checks boundaries and expected load, then looks for code to remove or reuse without changing behavior.
- Findings explain a concrete scenario, impact and the smallest safe fix. Open questions stay separate from the verdict.

## pencil [1.1.0] - 2026-12-22

### Changed
- `design` runs Pen end to end: it starts the app, opens, saves, and closes the file. The file is open in Pen only during the work, because Pen overwrites a version that Git put on disk

## pencil [1.0.0] - 2026-12-22

### Added
- New plugin for Claude Code and Codex: a `design` skill for a repo's pen.dev `.pen` file, and the pencil MCP server. It is enabled per repo, so other repos do not load the server

## schovi [2.0.1] - 2026-12-22

### Changed
- `feedback` loads its author mode from `author-mode.md` only when it replies on your own PR
- `feedback` and `address` share the review-thread query and the reply command in `references/pr-threads.md`. Repeated rules in both skills are gone

### Fixed
- `feedback` author mode: the `git log -L` command had a syntax error

## schovi [2.0.0] - 2026-12-22

### Removed (breaking)
- `jira-auto-detector`, `datadog-auto-detector`, and `gh-pr-auto-detector` skills. A mention of an issue, a PR, or a Datadog resource no longer triggers a fetch by itself. `debug`, `review`, and `publish` still fetch the source you give them, and the `jira-analyzer`, `gh-pr-reviewer`, and `datadog-analyzer` agents stay
- `plugins/schovi/templates/agent-template.md`

## workflow - 2026-12-22

### Removed
- The `workflow` plugin, its board dashboard (`package.json` bin `workflow-board`), and its trigger check. The repos that used it keep their tasks in `docs/backlog/`. Last version: 4.1.0

## schovi [1.29.0] - 2026-12-22

### Changed
- `debug` traces the root cause in the main context instead of spawning a subagent. The proposal has no token cap

### Removed
- `debug-executor` agent and its Codex twin. Its instructions moved into the `debug` skill

## schovi [1.28.0] - 2026-12-03

### Added
- `plugins/schovi/references/writing.md`: shared rules for text posted for other people (point first, no praise or filler, weight in the sentence). `feedback`, `address`, and `publish` follow it
- `feedback` posts your own dictated comments in your words, unmarked; AI-drafted comments start with `🤖`

### Changed
- `feedback` review body opens with an AI-review disclosure and the outcome, no praise or recap
- `feedback` approves by default when every finding is optional; with any Must/Should Fix it asks the user (`--auto` sends `COMMENT`)

## schovi [1.27.0] - 2026-10-22

### Added
- `publish` adds a Size section to the PR description: added and deleted lines split into 2-5 categories picked for that PR (`code / tests / docs`, `moved / refactored / new behavior`, ...), with generated and vendored files in a skippable row. Omitted when the whole diff is one category

## codex [1.3.0] - 2026-10-20

### Changed
- Model routing reads the live Codex catalog (`codex debug models`) instead of hardcoded `gpt-5.6-*` slugs, so new Codex releases need no plugin update. Guidance names roles (workhorse default, cheap, frontier) and skips models marked "previous" or "older"
- `codex-delegate.sh` without `-m` picks the catalog's top-priority model; without `-e` it uses that model's default effort. If the catalog is unreadable it omits `-m` and Codex uses its own config

### Added
- `codex-delegate.sh --models`: visible models by priority with default effort, supported efforts, and description

## schovi [1.26.0] - 2026-10-19

### Added
- `publish` checks the diff before writing the description: warns above 400 changed lines (or the repo's own limit, excluding lockfiles, generated code, snapshots, vendored files), on mixed concerns, and on noise (debug output, commented-out code, unrelated formatting) with `file:line`. Warnings only; it never blocks or edits
- `publish` description rules: settled wording, the opening sentences name the decision the change follows, and an author's own call counts as a decision when its reason comes from the source, the code, or the user. Never invent a decision or a reason

### Changed
- `publish` no longer requires a source link. Links are still collected; none found means no Context section. A repo's `AGENTS.md`/`CLAUDE.md` can make a link mandatory, which brings back the prompt
- `publish` targets the parent branch for a branch inside a `gh stack` (trunk for the bottom one) and opens the description with "Part N of M". Outside a stack the base stays the default branch

## workflow [4.1.0] - 2026-09-09

### Changed
- **`work` and `batch-work` merged into `run`.** One entry point for doing board work: a single task runs in this context (the old `work` loop), several tasks run one isolated worker each (the old `batch-work`), and a free-text ask is matched onto existing tasks, uncovered parts are groomed into new Ready tasks, overlapping tasks merge (acceptance-criteria subset rule; the absorbed file lands in `done/` with `Merged into NNN`), then it runs. Orchestrated runs preview the plan unless `--auto`; `--isolated` forces a worker for one task. Workers are told to run only the Task loop of the same file
- A task file is created only when something must read it later (a worker, a multi-unit plan, an existing match, or the user asking to track it). A one-unit free-text ask runs untracked with an ordinary commit and mints a task mid-way only if it grows
- Reports are `workflow/reports/run-<date>.md`; checkpoint commits are `run: checkpoint <id>`
- Codex: `use $run` replaces `use $work` and `use $batch-work`

## workflow [4.0.0] - 2026-09-09

### Changed
- **The plugin ships the lifecycle only.** Every skill is now a short guide to the board (mint, groom, move, implement, finish) and defers to the repo's own `AGENTS.md`/`CLAUDE.md` for validation, doc routing, test conventions, commit style, and fix-vs-ask. The `workflow/AGENTS.md` contract is no longer created or required; a legacy one is still read when present
- `framework-init` scaffolds folders, `status`, and `TEMPLATE.md`, and writes the `## Work tracking` pointer in the root `AGENTS.md`; no contract, no docs skeleton, no validator run
- `framework-doctor` is a light health check plus a **guides wizard**: the rules earlier versions enforced live in `references/guides.md` (validation before done, fresh-context acceptance check, readiness gate, commit conventions, doc routing, dependency gate, scope hand-back, specs-not-logs, tag vocabulary, batch runs, read discipline). The wizard classifies each guide against the repo's instructions, asks which to adopt, and writes the chosen ones under `## Work tracking`; it also offers to fold a legacy `workflow/AGENTS.md` into that section. Adopting nothing is a valid outcome
- Skill descriptions detect an initialized repo by the `workflow/` board, not by `workflow/AGENTS.md`; `scripts/validate-workflow-skill-triggers.py` follows

### Removed
- `acceptance-verifier` agent and the mandatory acceptance gate in `work`/`batch-work`; `work` checks criteria inline with evidence, and the fresh-context variant is an optional guide
- `validate_workflow.py` and its tests; no structural validation is enforced
- batch-work runtime adapter files (`references/claude-instructions.md`, `codex-instructions.md`); the dispatch rules are two lines in the skill
- `framework-doctor/references/codex-agents.md` (repo-local Codex agent parity is out of scope for a tracking framework)
- `framework-init/templates/AGENTS.md` (the contract template)

## workflow [3.9.0] - 2026-08-03

### Added
- **Dashboard card sorting** — a header select orders every column by task id (default) or by `priority:`, matching `./workflow/status`: lowest first, a task without a priority sorts last, id breaks ties. Lives in the query string as `?sort=priority`, so a prioritised view is as shareable as a filtered one

## workflow [3.8.0] - 2026-08-03

### Changed
- **Dashboard card detail reads instead of only editing.** Cards open as rendered markdown in a panel roughly twice the old width; draft/ready cards flip to the raw file behind an **Edit** button, so a groomed spec is readable without the reader parsing `##` and backticks. The renderer is ~30 lines inline (headings, lists, checkboxes, code, links, quotes, rules), escapes before it converts, and lives in a DOM-free `<script id="md">` block that `board.ts --selftest` evals and asserts against
- **Dashboard view state moved to the query string** — `?repo=&tags=&q=&done=1&task=repo/59`. A board view is now a shareable, bookmarkable link instead of per-browser `localStorage`, opening a card pushes history so Back closes it, and the open card survives a refresh

## workflow [3.7.0] - 2026-08-02

### Fixed
- **`batch-work` workers lost their structured return when dispatched as named agents.** Passing `name` to the `Agent` tool turns a worker into an addressable teammate — a peer session rather than a subagent — so the call stops blocking, the tool result is a spawn acknowledgement, and the worker's final message goes to its own session and is never delivered upstream. A transcript audit found this in four sessions: 13/13 named dispatches returned a 307-byte ack and no return, while 18/18 unnamed foreground dispatches returned the full `final_status` block. The orchestrator then reconstructed each unit's outcome from commit bodies, which records that code landed but silently drops the acceptance-gate verdict. The Claude adapter now states the two async-shaping arguments explicitly (no `name`, `run_in_background: false`) and why each alternative has no return channel

### Changed
- **The batch-work stall rule is now a dispatch-failure rule.** Its old wording told the orchestrator to resume a stalled worker "via `SendMessage`" — a recovery that only exists for addressable teammates, which is what pushed the model to name its workers and break the return path in the first place. A missing structured return is now diagnosed as a malformed dispatch first, the retry mechanism is delegated to the adapter (Claude re-dispatches, Codex's mailbox model legitimately resumes the same worker), and reconstructing a unit's outcome from its commits is explicitly not a substitute for the return

## workflow [3.6.0] - 2026-07-31

### Changed
- **Read files with `Read`, not `cat`/`sed -n`.** A transcript audit of 146 board sessions found shell reads to be the single largest token driver: the same contract, template, and source files re-read with `cat`/`sed -n` dump their bodies into the transcript raw, so they never deduplicate against the copy already in context and are re-read on every remaining turn. `work` and `groom` now carry a one-line tool-discipline rule (Bash is for state changes and process control; long output goes to a scratchpad file and gets `Grep`ed), and `batch-work`'s orchestrator allowance is bounded to shell that changes or reports state, closing the "cheap shell" loophole that let the orchestrator read files it was already forbidden to open

## workflow [3.5.0] - 2026-07-31

### Changed
- **The contract owns repo facts, the root `AGENTS.md` owns session-wide rules.** The contract template said "autonomy limits" belong in its Local notes, which is the wrong audience twice over: the contract is read per workflow command, so a plain session gets none of it, and `work` already carries the fix-and-continue vs stop-and-ask rule. The template header now routes autonomy, fix-vs-ask, and git/worktree safety to the root `AGENTS.md` and says not to keep a separate process doc restating either
- `framework-doctor`'s contract check also reports a second copy of the process: contract sections restating plugin-owned lifecycle or session-wide rules, and a rival `docs/workflow.md`-style process doc beside the contract (found by grepping for board references, not by guessing filenames). Reports line-level overlap against plugin, contract, and root `AGENTS.md`, names the residue owned nowhere else, and proposes deleting the copy rather than linking it — with any contradiction between the copies shown as evidence that the drift already happened. Residue is judged against the committed repo only: a rule living in a personal `~/.claude/CLAUDE.md` counts as uncovered, since teammates and other runtimes never see it, so it moves to the root `AGENTS.md` instead of being deleted as a duplicate
- `framework-doctor` also checks the root `AGENTS.md` still carries the `## Work tracking` pointer `framework-init` writes, and may edit that file when residue moves there (previously it only ever ran `git mv` or overwrote shipped files)

## workflow [3.4.0] - 2026-07-26

### Changed
- **Task ids are derived, not stored.** `workflow/next-task-id` is retired; `./workflow/status --next-id` computes the next id from the highest one across this checkout's task files, every sibling worktree's (uncommitted drafts included), and every id ever committed under `workflow/` on any ref. The counter conflicted on every merge and still handed the same number to two worktrees minting in parallel, so ids had to be rewritten by hand after a merge. `groom` and the board dashboard both mint this way; `framework-doctor` flags a leftover counter file for deletion

## workflow [3.3.0] - 2026-07-26

### Added
- **Per-task model routing** — optional `model: haiku|sonnet|opus` metadata line on a task file. `groom` sets it only on a task its reconnaissance proved mechanical (doc sync, rename, config bump, established pattern, no surviving judgment call); `batch-work` dispatches that unit's worker on the named tier and everything else inherits the session's model. The tier is frozen into the batch plan at selection time, because the task file leaves `ready/` the moment its unit starts and the grep can't be repeated. Claude-only; the Codex adapter ignores the line. Validator accepts the four aliases and rejects anything else

### Changed
- `acceptance-verifier` pinned to `sonnet`. It is read-only, evidence-per-verdict, and capped at 800 tokens of output, so it does not need the session's top tier. Revert by deleting one frontmatter line if a gap ever slips the gate
- `work`'s delegation rule names a tier per dispatch kind — `haiku` for bounded find/summarize, `sonnet` for mechanical edits and test generation — instead of inheriting the session model for every subagent. A dispatch needing a design call isn't bounded and stays inline

## schovi [1.23.0] - 2026-07-26

### Changed
- Analyzer agents pinned to the cheapest tier that does their job instead of inheriting the session model: `gh-pr-reviewer` → `haiku` (a `gh` passthrough with no judgment beyond the oversize branch, emitting up to 15k output tokens), `jira-analyzer` and `datadog-analyzer` → `sonnet` (fetch and condense). `debug-executor` keeps `inherit` — it makes root-cause calls

## workflow [3.2.2] - 2026-07-26

### Fixed
- `status` triggers on an explicit `/workflow:status` even when the invocation carries a follow-up question (tag scope, what can run in parallel, what a chain waits on). The old "do not use for work-prioritization questions" exclusion read as an opt-out for exactly those asks; it now excludes only generic project-status questions unrelated to the board
- `status` answers a question carried by the invocation directly, keeping only the sections that bear on it, instead of emitting the full five-section overview

## workflow [3.2.1] - 2026-07-25

### Fixed
- `work` step 7 states the `in-progress/` move must happen before the first file edit, with the reason (the folder IS the status, so work started in `ready/` is invisible on the board and orphaned if the session dies). Batch workers were implementing first and moving later
- `batch-work` no longer restates `/work`'s steps in its dispatch prompt. The partial list (it named the `done/` move but not the `in-progress/` one) read as the authoritative loop and the worker followed it over the skill. The prompt now carries only what `/work` can't know: which task, unattended mode, return schema

## workflow [3.2.0] - 2026-07-25

### Added
- **`groom` capture mode** — invoked with no id while exploration findings are already in context, it mints one task per independently deliverable outcome, skips reconnaissance the exploration already paid for, and runs one interview round across the whole batch instead of one per task
- **Readiness gate** in `groom`: a task leaves `draft/` only when acceptance criteria come from code actually read, ownership surfaces are named from opened files, no spec-changing decision is open, and it fits one `/work` loop. Misses stay in `draft/` with an `## Open questions` section so the next groom resumes instead of re-interviewing; capture mode reports a ready/draft line per task so overriding a call is one line
- `## Open questions` is a documented draft-only template section; the validator now rejects a non-empty one in `ready/` or `in-progress/` (an unanswered question there is a guess `/work` would have to make)

### Changed
- `groom` can now be invoked implicitly after an exploration, audit, or review produces concrete work items to track (still only in a repo with `workflow/AGENTS.md`)

## workflow [3.1.0] - 2026-07-25

### Added
- **Task tags** — optional `tags: api, ui-polish` metadata line, valid in any status folder: comma-separated lowercase slugs for searching and grouping. Validator rejects non-slug tags; `groom` sets 1–3 tags per task, reusing the vocabulary already on the board
- `./workflow/status`: `--tag NAME` (repeatable, ANDed) filters the board, `--tags` prints the tag vocabulary in use with counts, and tasks show their `#tag`s. No tag registry file — the vocabulary is derived from the task files, so it can't drift
- Dashboard: `#tag` badges on cards (click to filter), tag filter chips in the header (AND across selections, persisted), and tags included in the text filter
- `framework-doctor`: backfills missing `tags:` on live tasks (proposals from the existing vocabulary, report → approve → apply, `done/` untouched) and flags single-use or near-duplicate tags for consolidation

## workflow [3.0.0] - 2026-07-16

### Changed (breaking)
- **`framework-check` → `framework-doctor`**, and it is no longer a migrator. The skill is now validate + cleanup only: run the validator, refresh drifted shipped files (`status`, `TEMPLATE.md`) against the plugin templates, sanity-check the contract, check Codex agent parity. The legacy-layout migrator (markdown boards, M-number/milestone IDs, card→file conversion, superseded-skill and scout-agent cleanup, stale-routing rewrites) is retired now that all repos are on the folder model — migrate any remaining legacy board by hand. Command, skill directory, and bundled validator path all move to `framework-doctor`
- **Claude/Codex parity for the acceptance gate**: `work` step 11 now spawns the registered `acceptance-verifier` agent on Codex too (`spawn_agent`, `fork_turns: none`), so the adversarial check runs in genuine fresh context on both runtimes instead of an inline self-check. Inline falsification remains only as a fallback when agent-spawning is unavailable
- **Runtime-neutral interview**: `groom` and `framework-init` no longer name the Claude-only AskUserQuestion tool as the mechanism — they ask via AskUserQuestion on Claude, plain chat questions on Codex
- `work` lifecycle tightened: the full validation gate and acceptance gate now run on the *final* tree (doc sync folded into implement; any post-gate edit re-runs the gates); argless `/work` resumes an interrupted `in-progress/` task before picking Ready; the ad-hoc (taskless) path is defined explicitly; completion drops the now-moot `priority:` line
- `groom`/`work` sizing guidance condensed (was restated at length in both); `groom` records the implementation boundary in Spec/Notes (matching the template) and won't silently reopen a `done/` task

### Removed
- **batch-work scoped partial-resolve (rung 3)**: an unattended batch no longer auto-implements a slice of an ungroomed draft/in-progress dependency. A dependency it can't satisfy in-batch (not pullable whole, or blocked/external) drops the dependent and reports it. This also removes the `/work` dependency-gate override that only batch-work could invoke

### Added
- Validator: dependency-cycle detection, required `workflow/TEMPLATE.md` and `workflow/reports/`, and lenient `done/` archive handling (legacy filenames/headings accepted, only a `done:` date required). Fixture tests in `test_validate_workflow.py`
- batch-work: `needs_regroom` is a first-class worker outcome that stops the queue; a stopped run's report is no longer overwritten by a later same-day run

### Fixed
- Renamed batch-work dispatch adapters `references/claude.md`/`codex.md` → `claude-instructions.md`/`codex-instructions.md` so they are no longer auto-loaded as `CLAUDE.md` memory on case-insensitive filesystems

## workflow [2.1.0] - 2026-07-10

### Changed
- `groom`: the single-round "ask once" step becomes **interview to intent** — open-ended AskUserQuestion rounds until ~95% confidence in what the user actually wants (not what they think they should want), stopping the moment intent is unambiguous and skipping entirely when code + docs already decide it. Spec-writing guidance added: don't bake speculative enumerations into the spec as hard commitments (write them as "verify whether X needs change; skip with a reason"), and keep acceptance criteria as observable outcomes rather than name-by-name rosters that delivery can silently fall short of
- `work`: a `not ready` acceptance-gate verdict can no longer be cleared by argument alone. Gaps that are accepted environment constraints, user-authorized substitutions, or deliberate scope narrowings must be surfaced to the user for an explicit call before committing. The completion report must call out anything the spec named but the change didn't deliver, with the reason — not buried only in the task file's Notes

## schovi [1.19.0] - 2026-07-10

### Added
- Codex agent registration: each `AGENT.md` now has a generated `agent.toml` twin (`plugins/schovi/agents/*/agent.toml`) so jira-analyzer, gh-pr-reviewer, datadog-analyzer, and debug-executor are spawnable in Codex sessions, not just reference material. `scripts/sync-codex-agents.py` regenerates the twins from the AGENT.md source of truth (verbatim prompt, MCP-only tools → `read-only` sandbox, Bash/full access → `workspace-write` + network) and symlinks them into `~/.codex/agents/` — Codex plugins cannot ship registered agents natively yet, so global registration bridges the gap. `--check` mode validates without writing. Retire the script when Codex plugin manifests gain an `agents` key

## workflow [2.0.0] - 2026-07-10

### Changed
- **Folder-based board** replaces the markdown board: tasks are single `NNN-slug.md` files in `workflow/{draft,ready,in-progress,blocked,done}/` — the folder IS the status, so every transition is one `git mv` (cheaper and less error-prone than board-line edits, no board merge-conflict hotspot, and the board↔task-file consistency class of bugs disappears). The two card shapes (inline board line vs task file) collapse into one: every task is a file, tiny ones are tiny files. `done/` replaces the separate archive
- Task-file format: first line `# NNN — Title`, then metadata lines — sparse `priority: N` orders ready (lowest = next, insert-between without renames), `gate:` explains blocked, `done: YYYY-MM-DD` dates done. Status is never written inside the file
- Board view: shipped `./workflow/status` script (zero-dependency python3, installed by framework-init with `.gitkeep`s for the empty status folders) prints In progress / Ready (priority order) / Draft / Blocked / Done; `--done N|all` controls history depth. `/workflow:status` uses it per repo for the cross-repo table
- Validator rewritten for the folder model (simpler: no link/board cross-checks) and framework-check migration extended: board cards become files in status folders (Ready order → sparse priorities), interim `workflow/board.md` layouts are detected and migrated the same way

## workflow [1.1.0] - 2026-07-10

### Added
- `acceptance-verifier` subagent: fresh-context adversarial gate before the completion commit. Receives the task's acceptance criteria and diff scope, tries to falsify each criterion (observation over inference, evidence per verdict, ambiguity → fail/unverifiable), returns per-criterion PASS/FAIL/UNVERIFIABLE plus a ready/not-ready verdict, max 800 tokens, report-only. `work` gains an acceptance-gate step (only `ready` proceeds to the completion commit; skipped for ad-hoc asks without written criteria; Codex runs the pass inline); `batch-work` requires the verdict in each task's return. Registered for Codex via `scripts/sync-codex-agents.py`

## workflow [1.0.0] - 2026-07-10

### Added
- New `workflow` plugin unifying the groom/work/board framework previously duplicated across photo-deduplicator, rift-drifter, and warpiq. The unit of work is a **task**; each repo keeps a markdown kanban (`workflow/board.md`, section = status), optional task files (`workflow/tasks/`), archive, reports, and an ID counter under `workflow/`. Repo-specific facts (project one-liner, validation commands, verify-skill mapping, doc routing, decision log) live in a `workflow/AGENTS.md` contract the skills read first
- `groom`: one read pass, one question round, one rewrite; ≤15-line specs fold into the board line, larger ones get a task file; one groom commit per session
- `work`: minimal loop (routed docs → plan in chat → implement → validate → verify → doc sync). Reduced commit ceremony: In progress board move stays uncommitted and rides in the atomic completion commit; all task commits prefixed `task NNN:`; no git tags
- `batch-work` (renamed from batch-run): sequential isolated subagents over Ready tasks, clean-tree gate between tasks, stop-on-failure with preserved state, report in `workflow/reports/`
- `status`: read-only cross-repo board overview (scans `~/work/*/workflow/board.md`)
- `decision`: append-only `D<N>` decision records
- `framework-init`: scaffolds `workflow/` from bundled templates, writes the contract (pre-filled by repo inspection), optional docs skeleton, routes root AGENTS.md to the plugin
- `framework-check`: bundled zero-dependency `validate_workflow.py` (exit 0 valid / 1 issues / 2 legacy-or-missing) plus guided migration: moves `docs/board.md` and task files into `workflow/`, renumbers active M-ID cards only (archives/tags untouched), switches milestone/card vocabulary to task, deletes superseded repo skills (groom/work/batch-run) and scout agents, ensures Codex parity for kept repo agents (generates missing `.codex/agents/*.toml` twins per bundled `references/codex-agents.md` pairing rules, verifies the Codex skills symlink), and reroutes repo instructions to the plugin. Reports first, applies on approval, re-runnable on partial migrations

## [1.18.0] - 2026-06-15

### Added
- `feedback` skill: posts feedback to a GitHub PR in two directions. **Reviewer mode** turns review findings (or dictated comments) into inline + general comments with an optional Approve / Comment / Request-changes verdict; anchors inline comments from review context first and only re-fetches the diff when ambiguous. **Author mode** replies to open change-request threads on your own PR, drafting each reply from the commits/diff since that review (evidence-gated — never claims a fix that isn't in the diff) and never resolving threads. Both always preview before posting and fall back to text output when no PR link is given. Pairs with `/schovi:review`

## [1.17.0] - 2026-06-07

### Added
- `datadog-auto-detector` skill: Datadog auto-detection extracted from `debug` (restores the pre-1.7.0 standalone detector in a slimmer structure)
- `gh-pr-auto-detector` skill: GitHub PR auto-detection extracted from `review`
- `publish` conditional reference `references/jira.md`: Jira integration (analyzer spawn, summary usage, graceful degradation) is read only when a Jira reference is present, keeping the main flow generic for repos without Jira
- Frontmatter descriptions for `datadog-analyzer` and `debug-executor` agents (previously surfaced as "Agent from schovi plugin" in agent listings)

### Changed
- `debug` and `review` are single-mode explicit skills; auto-detection moved to the dedicated detector skills and their descriptions describe one concern each
- `jira-auto-detector` rewritten to the shared detector structure (505 → ~110 lines); stale `/analyze-problem` integration section removed
- Subagent naming docs corrected: all agents live under `agents/` and register as `plugin:agent:agent`

### Fixed
- `publish` and `review` spawned non-existent `schovi:jira-auto-detector:jira-analyzer`; corrected to `schovi:jira-analyzer:jira-analyzer` (regression of the 1.7.0 fix)
- Claude plugin manifest description still mentioned the removed `adr` skill; marketplace entry description was stale (referred to problem analysis / specification / autonomous implementation)

## [1.16.2] - 2026-05-22

### Changed
- Moved subagent scaffold out of `schovi/agents/` so the harness no longer surfaces it as a real agent type. The file is now at `schovi/templates/agent-template.md` and is documentation-only (no `name:` frontmatter), saving the tokens that `schovi:template-agent` was spending in every session's agent listing.

## [1.7.0] - 2026-04-01

### Changed
- **Consolidated skills**: Merged `gh-pr-auto-detector` into `review` skill (dual-mode: explicit review + auto PR detection)
- **Consolidated skills**: Merged `datadog-auto-detector` into `debug` skill (dual-mode: explicit debug + auto Datadog detection)
- **Removed `adr` skill** and its template
- **Removed deprecated agents**: `gh-issue-analyzer` and `gh-pr-analyzer` (replaced by `gh-pr-reviewer`)
- **Fixed subagent_type references**: Corrected `jira-analyzer` from `schovi:jira-auto-detector:jira-analyzer` to `schovi:jira-analyzer:jira-analyzer`
- **Improved jira-auto-detector description**: Added explicit skip conditions for better auto-detection accuracy
- Updated documentation across CLAUDE.md, README.md, architecture docs, and agent/skill references

### Removed
- `schovi/skills/gh-pr-auto-detector/` (absorbed into review skill)
- `schovi/skills/datadog-auto-detector/` (absorbed into debug skill)
- `schovi/skills/adr/` and `schovi/templates/adr/`
- `schovi/agents/gh-issue-analyzer/` and `schovi/agents/gh-pr-analyzer/`
- `doc/skills/gh-pr-auto-detector.md` and `doc/skills/datadog-auto-detector.md`
- `doc/agents/gh-issue-analyzer.md` and `doc/agents/gh-pr-analyzer.md`

## [1.6.0] - 2025-01-04

### Added
- **Datadog Integration** (read-only observability)
  - `datadog-analyzer` subagent for context-isolated observability data fetching
  - `datadog-auto-detector` skill for automatic Datadog mention detection
  - Support for all Datadog resource types (logs, metrics, traces, incidents, monitors, services, dashboards, events, RUM)
  - URL parsing for Datadog links across all resource types
  - Natural language query detection ("error rate of service", "show logs for service")
  - Intent classification (Full Context, Specific Query, Quick Status, Investigation, Comparison)
  - Smart conversation history checking to avoid duplicate fetches
  - 75-80% token reduction for Datadog analysis (10k-50k → ~800-1200 tokens)
  - Integration with Datadog MCP server (`mcp__datadog-mcp__*` tools)
  - Comprehensive error handling and edge case management

### Changed
- Plugin description updated to include Datadog integration
- Workflow now supports observability data integration for analysis and debugging

## [1.5.0] - 2025-01-04

### Added
- **Pull Request Creation**: `/schovi:publish` command
  - Automated branch pushing with upstream tracking
  - Smart PR description generation (spec → Jira → commits)
  - Multiple input options (Jira ID, spec file, auto-detection)
  - Flags: `--draft`, `--base`, `--title`, `--no-push`, `--spec`
  - Structured PR format: Problem / Solution / Changes / Other
  - Branch validation (blocks main/master, naming checks)
  - Clean state validation (no uncommitted changes)
  - Confetti celebration on successful PR creation
- **Context-Aware File Detection**: Commands auto-detect spec files and Jira IDs from branch names and conversation
- **Commit Naming Unification**: Simplified command naming to use unified action verbs

### Changed
- Workflow now complete: Analysis → Spec → Implementation → Commit → PR
- Documentation updated with PR creation examples and flow

## [1.4.0] - 2025-01-03

### Added
- **Structured Git Commits**: `/schovi:commit` command
  - Conventional commit format with automatic type detection
  - Smart branch validation (blocks main/master)
  - Branch name validation against Jira ID
  - Multi-line commit messages with title, description, bullets, references
  - Optional external context fetching (Jira, GitHub issue, GitHub PR)
  - Diff analysis for intelligent message generation
  - Flags: `--message`, `--staged-only`, `--type`
  - Automatic change staging with git add
  - Commit verification and success reporting

### Changed
- **Analysis Generation Refactored**
  - Context isolation via `analysis-generator` subagent
  - Analysis artifacts saved to files by default (`analysis-[jira-id].md`)
  - Support for quick vs full analysis modes (`--quick` flag)
  - Multiple output destinations (terminal/file/Jira)
  - New output flags: `--output PATH`, `--no-file`, `--quiet`, `--post-to-jira`
  - Consistent architecture with plan pattern
  - Token efficiency: 30-40% savings in main context
  - Analysis template (`templates/analysis-template.md`) documents structure
- Updated workflow: Analysis now produces reusable artifacts
- Matches plan pattern: Exploration → Subagent → Output Handling

## [1.3.0] - 2024-12-15

### Added
- **Implementation Execution**: `/schovi:implement` command
  - Autonomous task execution with full autonomy mode
  - Parse specs to extract implementation tasks and acceptance criteria
  - Execute tasks sequentially without interruptions
  - Phase-based git commits with descriptive messages
  - Project type detection (Node.js, Python, Go, Ruby, Rust)
  - Automatic validation (linting, type checking, tests)
  - Auto-fix validation issues when possible
  - Acceptance criteria verification
  - Uses Haiku model for efficient execution
  - Comprehensive error handling and progress reporting

### Changed
- Updated workflow documentation in CLAUDE.md (Phase 4 added)
- Completes the workflow: Analysis → Spec → Implementation

## [1.2.0] - 2024-12-10

### Added
- **Specification Generation**: `/schovi:plan` command
  - Implementation spec generation from analysis
  - `spec-generator` subagent for context-isolated spec creation
  - Flexible input sources (conversation, Jira, file, from-scratch)
  - Multiple output options (terminal, file, Jira posting)
  - Full and minimal spec templates
  - Bridges analysis and implementation workflow

### Changed
- Updated workflow documentation in CLAUDE.md (Phase 2 added)

## [1.1.0] - 2024-12-05

### Added
- **GitHub PR Integration**
  - `gh-pr-analyzer` subagent for context-isolated PR fetching
  - `gh-pr-auto-detector` skill for automatic PR detection
  - Intent classification (reviews/CI/full context)
  - Repository context detection from git remote
  - 75-80% token reduction for PR analysis

### Changed
- Enhanced documentation with PR examples

## [1.0.0] - 2024-12-01

### Added
- Initial release
- `/analyze` command for deep problem analysis
- Smart clarification detection
- Deep codebase analysis workflow
- Multi-option solution proposals
- **Jira Integration** (read-only)
  - `jira-analyzer` subagent for context-isolated fetching
  - `jira-auto-detector` skill for automatic detection
  - 75% token reduction for Jira analysis
- Sonnet model for thorough analysis
- Context isolation architecture
- Three-tier integration pattern (Skills → Commands → Subagents)

[1.6.0]: https://github.com/schovi/claude-schovi/compare/v1.5.0...v1.6.0
[1.5.0]: https://github.com/schovi/claude-schovi/compare/v1.4.0...v1.5.0
[1.4.0]: https://github.com/schovi/claude-schovi/compare/v1.3.0...v1.4.0
[1.3.0]: https://github.com/schovi/claude-schovi/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/schovi/claude-schovi/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/schovi/claude-schovi/compare/v1.0.0...v1.1.0
[1.0.0]: https://github.com/schovi/claude-schovi/releases/tag/v1.0.0
