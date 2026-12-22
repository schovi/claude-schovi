---
name: design
description: Draw, edit, review, and export a repo's pen.dev (Pencil) `.pen` design file through the pencil MCP, and keep its boards in step with the code. Use whenever a task touches a `.pen` file, asks to design before code, explore or brainstorm a design, compare alternatives, or mock up a screen in a repo that has a `.pen` file, and at the end of a task that changes how a screen with a board looks. Skip it for changes nobody can see.
---

# Design in pen.dev

This skill holds what is the same in every repo. **The repo's own rules win**: `AGENTS.md`, a design skill in the repo, and the board index next to the `.pen` file (`PEN.md` or `README.md`). Read those first. They own the file path, node IDs, board conventions, and how to render the real app.

## Find the file

`git ls-files '*.pen'`. A repo has one design file, so never add a second one. If there is none and the user wants a design, create `docs/design/<repo>.pen` with `open_document`, and a `README.md` next to it that lists the boards with their node IDs.

## Open it

The pencil MCP only works while the Pen app runs.

1. Run `open <path>.pen`, or call `open_document` with the absolute `file://` URI. `open` also starts Pen.
2. Call `get_app_state` and check that the file is listed. While Pen starts, the call fails with a connection error. Call it again.
3. Read Pen's own skill once per session: `read_skill()`, then `execute.md` and `pen-schema.md`. It owns the API, so check it before you trust a snippet from anywhere else.

The tool prefix differs per runtime, so go by the tool name (`get_app_state`, `execute`, `save`). In Claude Code the tools can be deferred: load them with ToolSearch, query `+pencil`. If there are no pencil tools at all, the plugin is not enabled in this repo. Tell the user, and point to the `pencil` setup in the `schovi/claude-schovi` README.

## File safety

- Pass the absolute file URI of this repo's file to `execute` and `save`. Pen can hold other repos' files open. Never touch them.
- Never read, grep, or edit a `.pen` file on disk. Use the MCP only.
- Pen does not reload a file that changed on disk, and a later save writes the old content back. Before a pull, rebase, checkout, or move touches the file, call `save`, then `close_document`. Open it again after.
- **Worktrees:** Pen edits the file at the path you opened. Open the one inside your worktree and commit it on your branch.
- Place new top-level boards with `FindEmptySpace`, so they do not overlap others.
- Write exports and review renders to a temporary folder. Never commit them.
- Keep image fills in an `assets/` folder next to the file. Delete one when no board uses it.

After a change, call `save` with the file URI. Then check that `git status --short` lists the file.

## Two ways to change a screen

Every screen has at most one **current** board, which shows what ships. Git keeps the history.

**Design first.** The user wants to see and agree before code, or asks for a design round, an exploration, or alternatives. Draw it in the `.pen` file, not as an HTML mockup, a loose image, or prose alone.

1. Copy the whole current board to just below it. Name it `<current name> · Next`, and note on it that it is not built. Change only what the next version changes.
2. Draw alternatives as states side by side inside the Next board. Give each a one-line caption: what it changes, and its cost. Recommend one. When the user picks, delete the others.
3. Iterate until the user agrees. Do not build before that.
4. Build. Then redraw the current board from the build, and delete the Next board in the same task.
5. While a Next board is open, list it in the board index.

**Build together.** The user and the agent build in one session without a separate approval. Change the code and the current board in the same task. There is no Next board.

**Rejected.** Delete a dropped Next board. If the user asks to keep it, rename it `<topic> · Rejected for now`, move it away from the current boards, and put the date and reason in its caption.

## Redraw a current board

1. Render or run the real app and draw from what it shows, never from memory.
2. If the app contradicts the repo's spec or decisions, that is a bug to fix or raise. Do not draw it as intended.
3. Redraw every affected state in place. Draw only what ships.
4. Compare each changed state with the real render, side by side.
5. Save, and commit the `.pen` file with the code change.

If Pen will not start or the MCP fails, finish the code. Then tell the user that the board update is pending, and record it in the board index.

## Snippets

Print compact rows, not whole subtrees.

```js
// Every board on every page
for (const p of Pages()) Get(p.id, (n, c) => { if (c.depth === 1) { c.skipChildren(); Print(p.name, "|", n.id, "|", n.name) } })
// Outline of one board, 4 levels deep, with sizes
Get("<node>", (n, c) => { if (c.depth <= 4) Print("  ".repeat(c.depth) + n.name, Math.round(c.bounds.width) + "x" + Math.round(c.bounds.height)); else c.skipChildren() })
// One board as a file, at 1x
Export(["<node>"], "png", "/tmp/<repo>-board", {scale: 1})
```
