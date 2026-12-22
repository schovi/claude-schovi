# Second reviewer

Another model reviews the same target on its own. You then check its findings and merge them into your review.

1. **Collect the input.** For a PR, ticket, or URL, save what you fetched (description, diff) to a temporary folder. A read-only Codex task has no network in its shell.
2. **Write the prompt.** Give the intent of the change, never your opinion of it:

   > Use the `review` skill of the `schovi` plugin on `<target>`. Read `<saved files>` for the description and the diff. Review alone, without a second reviewer. Do not post or send anything, and do not change files. The change should `<intent, in one or two sentences>`. Return every finding with its file and line, the trigger, the consequence, and the smallest fix. Then list what you could not verify.

   If the branch is not checked out, tell the reviewer to rely on the diff.
3. **Start it before your own review**, in the background, read-only, with high effort. Use the model that the user named, or the default of the other family.
   - **T3 Code:** T3's own delegation tools
   - **Terminal:** the `tandem` tools `start` and `wait`
   - **The named model is from your own family:** a native subagent
   - **No tool, or the start fails:** say so in one line and review alone. Do not start another CLI through the shell
4. **Do your own review** without waiting.
5. **Check each of its findings** against the code. For an unclear one, send the reviewer a follow-up question.
6. **Merge** both lists into one report. Join duplicates, and mark who found each issue. Under **Rejected**, list the findings you dropped with the reason in one line each. Name the reviewing model, or say "default model" if the tool does not report it.
