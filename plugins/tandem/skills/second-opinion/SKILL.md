---
name: second-opinion
description: Get an independent code review from the other model family (Claude asks Codex, Codex asks Claude) through the tandem tools, then check and merge the findings. Use when the user asks for a second opinion, a cross-model review, or "ask Codex/Claude to review this". Skip it for a normal review by the current agent.
---

# Second opinion

The other agent reviews alone. It sees nothing of this session, so it cannot repeat your assumptions.

1. **Settle the target:** uncommitted changes, a branch, a commit, or a PR. The default is the current branch and its uncommitted changes.
2. **PR only:** save the description and the diff to a temporary folder with `gh`, because a read-only Codex task has no network. Give the reviewer both paths. If the PR branch is not checked out, tell it to rely on the diff.
3. **Call `start`** with the other agent, the absolute repo path, and high effort. Leave the model at its default unless the user names one. Keep it read-only. Prompt:

   > Use the `review` skill of the `schovi` plugin on `<target>`. Do not post anything and do not change files. The change should `<intent, in one or two sentences>`. Return every finding with its file and line, the trigger, the consequence, and the smallest fix. Then list what you could not verify.

   State the intent of the change, not your opinion of it. If you have other work, set `background` and collect the review with `wait`.
4. **Check each finding** against the code before you report it. For an unclear one, ask the reviewer with `send`.
5. **Report** the confirmed findings, ranked by severity. List the ones you rejected, with the reason in one line each. Name the reviewing model.

If the tandem tools are missing, say so. In a T3 Code session, use T3's own delegation instead.
