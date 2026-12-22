---
name: design
description: Draw, edit, review, and export a repo's pen.dev (Pencil) `.pen` design file through the pencil MCP, and keep its boards in step with the code. Use whenever a task touches a `.pen` file, asks to design before code, explore or brainstorm a design, compare alternatives, or mock up a screen in a repo that has a `.pen` file, and at the end of a task that changes how a screen with a board looks. Skip it for changes nobody can see.
---

# Design in pen.dev

This skill holds what is the same in every repo. **The repo's own rules win**: `AGENTS.md`, a design skill in the repo, and the board index (the one `AGENTS.md` names, or `PEN.md` or `README.md` next to the `.pen` file). Read those first. They own the file path, node IDs, board conventions, and how to render the real app.

One exception: [Run Pen yourself](#run-pen-yourself) always applies. When a repo's steps stop at "save" or "commit", still close the file.

## Find the file

`git ls-files '*.pen'`. A repo has one design file, so never add a second one. If there is none and the user wants a design, create `docs/design/<repo>.pen` with `open_document`, and a `README.md` next to it that lists the boards with their node IDs.

## Run Pen yourself

The user does not touch the Pen app. You start it, open the file, save it, and close it.

Pen keeps its own copy of an open file. It does not notice when Git changes the file on disk, and the next save overwrites the new version. So **the file is open in Pen only while you work on it.**

### Start

1. Call `get_app_state`. If it cannot connect, Pen is not running: go to step 3.
2. If this repo's file is already open, that copy can be stale. Note `git status --short -- <path>.pen`, call `close_document`, and check the status again.
   - No change: Pen had no edits, and nothing was lost.
   - The file is now modified: Pen had unsaved edits, and closing wrote them over the file on disk. Copy the file to a temporary folder, and ask the user whether to keep those edits or the committed version.
3. Bring the branch up to date the way the repo does it, while the file is closed.
4. Run `open -a Pen <absolute path>.pen`. This starts Pen when needed.
5. Call `get_app_state` until it lists the file. While Pen starts, the call fails with a connection error, so retry for up to a minute.
6. Read Pen's own skill once per session: `read_skill()`, then `execute.md` and `pen-schema.md`. It owns the API, so check it before you trust a snippet from anywhere else.

### While you work

- Call `save` after each finished change. Pen does not save on its own while the file is open.
- Before any Git command that can change the file (pull, rebase, merge, checkout, stash, restore): `save`, `close_document`, run the command, then open the file again.

### End

1. Call `save`, then `close_document`. Do both even when the task stops early.
2. Check that `git status --short` lists the file, and commit it with the change.
3. If the user wants to look at a board, open the file again after the commit. The next Start handles that open copy.

### Both sides changed the file

Git cannot merge a `.pen` file. With the file closed in Pen, copy your version to a temporary folder and take the other side's version. Then open it and redraw your change on top. Ask the user first if your version holds edits you did not make.

### Tools

The tool prefix differs per runtime, so go by the tool name (`get_app_state`, `execute`, `save`). In Claude Code the tools can be deferred: load them with ToolSearch, query `+pencil`. If there are no pencil tools at all, the plugin is not enabled in this repo. Tell the user, and point to the `pencil` setup in the `schovi/claude-schovi` README.

## File safety

- Pass the absolute file URI of this repo's file to `execute`, `save`, and `close_document`. Pen can hold other repos' files open. Never touch them, and never quit Pen.
- Never read, grep, or edit a `.pen` file on disk. Use the MCP only.
- **Worktrees:** Pen edits the file at the path you opened. Open the one inside your worktree and commit it on your branch.
- Place new top-level boards with `FindEmptySpace`, so they do not overlap others.
- Write exports and review renders to a temporary folder. Never commit them.
- Keep image fills in an `assets/` folder next to the file. Delete one when no board uses it.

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
5. Finish with the [End](#end) steps.

If Pen will not start or the MCP fails, finish the code. Then tell the user that the board update is pending, and record it in the board index.

## Snippets

Print compact rows, not whole subtrees. `TakeScreenshot([id])` fits into 400 px. To check detail, use `TakeScreenshot([id], "detail")` on the smallest frame that shows it.

```js
// Every board on every page
for (const p of Pages()) Get(p.id, (n, c) => { if (c.depth === 1) { c.skipChildren(); Print(p.name, "|", n.id, "|", n.name) } })
// Outline of one board, 4 levels deep, with sizes
Get("<node>", (n, c) => { if (c.depth <= 4) Print("  ".repeat(c.depth) + n.name, Math.round(c.bounds.width) + "x" + Math.round(c.bounds.height)); else c.skipChildren() })
// One board as a file, at 1x
Export(["<node>"], "png", "/tmp/<repo>-board", {scale: 1})
```
