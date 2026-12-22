---
name: review
description: "Review PRs, tickets, URLs, branches, commits or local changes for correctness, risk and simplification. Use for code reviews and overengineering checks, and with --with <model> when the user wants a second opinion from another model. Skip casual PR questions and requests to post feedback."
disable-model-invocation: false
user-invocable: true
---

# Review

Structured code review: risk, security, performance, issues, verdict.

Casual PR mentions ("what is #123 about?") are not review requests. Answer them directly. Posting the findings back to GitHub belongs to `/schovi:feedback`.

**Report every issue you find, then rank it.** Don't pre-filter to what feels important enough to mention. The Must Fix / Should Fix / Consider split is the filter, and it happens after the search, not during it.

```bash
/schovi:review https://github.com/owner/repo/pull/123
/schovi:review owner/repo#123
/schovi:review #123
/schovi:review PROJ-123
/schovi:review https://any/source/url
/schovi:review ./spec.md
/schovi:review this branch
/schovi:review #123 --with <model>   # adds a second reviewer from the other model family
```

For a faster, shallower pass, lower the session effort rather than asking for a lighter review.

**Second reviewer:** only when the user passes `--with` or asks for another model's opinion, read `second-reviewer.md` next to this file and follow it. Never add one on your own.

## Codex

If custom subagents are unavailable, run the fetch inline with the `gh` commands in `plugins/schovi/agents/gh-pr-reviewer/AGENT.md`, then review as written below.

---

## 1. Get the code

**GitHub PR** (URL, `owner/repo#123`, or `#123`). For a bare number, resolve the repo from conversation history, then `git remote get-url origin`, then ask.

- **PR is in the current repo**: read it directly. `gh pr diff <N>` plus `gh pr view <N> --json title,body,reviews,comments` and `gh pr checks <N>`. Faster than a subagent round-trip and you keep full fidelity
- **PR is in another repo, or is very large**: spawn `schovi:gh-pr-reviewer:gh-pr-reviewer`

**Ticket key or any other source URL**: read the plugin's `../../references/sources.md` and follow it. It resolves the reference against whatever tracker, doc tool, or vendor owns the host, and returns the criteria to review against.

**Local branch** (`this branch` or no argument): `git diff` against the base branch.

**Local changes or commit**: respect the requested scope. Include untracked files for uncommitted changes. Use `git diff --cached` for staged changes and `git show <sha>` for a commit.

**File path**: read it.

## 2. Read enough to be right

The diff alone hides most real bugs. Open the files it touches in full, so you can see the function the changed line sits in and the invariants around it. Then follow what the change actually depends on: what the changed code imports, and what imports the changed code. A caller that now gets a different return shape is the bug the diff can't show you.

Read what the change warrants. A one-line config edit needs its call sites; a refactor across a service needs the surface it touches. Skip lock files and generated output. If you stopped short of something relevant, say so in the review rather than reviewing it blind.

## 3. Analyze

Trace a realistic input through the affected callers, storage and output. Check values on both sides of each changed limit.
Infer expected traffic, data volume and concurrency from the repo. State assumptions that affect severity.

- **Functionality**: edge cases, error handling, return values, does it do what the PR says it does
- **Security**: injection, XSS, auth and authorization gaps, data leaks, missing input validation, CSRF
- **Performance**: repeated queries, unbounded growth, contention, races between workers and unnecessary re-renders at the expected load
- **Testing**: for risky changes, identify a specific regression a missing test would catch
- **Architecture**: coupling, cohesion, separation of concerns, whether this fits how the repo already works
- **Quality**: readability, duplication, single responsibility, complexity

And scan for the recurring ones: TODO/FIXME left behind, debug logging, commented-out code, hardcoded values and magic numbers, inconsistent naming, unhandled async errors, race conditions, leaked resources.

Verify each finding against a caller, test or requirement. Give the trigger, observed or predicted consequence, and smallest safe fix.
Put unresolved questions under **Not verified** with the evidence needed to answer them. Keep them out of the verdict.

## 4. Simplify

Make a separate pass over what the change adds. What can disappear while preserving the required behavior?
Look for unused options, duplicate paths, one-use abstractions and dependencies the platform already covers.
Name the code to remove or the existing helper to reuse. Explain which maintenance cost or failure mode disappears.
Check callers and public contracts first. Preserve validation, error handling, security, accessibility and meaningful tests.
Rank concrete simplifications with the other findings. Skip changes that only save lines or express a style preference.

## 5. Output

Terminal only. No files.

```markdown
# Code Review: [identifier]

## Summary

[2-3 sentences: what this does and where it stands.]

## Risk Assessment

**Risk Level:** [Low / Low-Medium / Medium / Medium-High / High]

- [Technical risk, test coverage, data/schema changes, deployment risk]

## Security Review

[Always present. Concerns get file:line, classification, impact, recommendation.
Nothing found: say what you actually verified, don't just say "no issues".]

## Performance Impact

[State the expected load and what you checked. Explain any limits.]

## Key Changes

- **[2-5 word title]**
  - [detail with file:line]

## Issues Found

### Must Fix
1. **[Title]** (file:line)
   - [Concrete scenario and evidence]
   - [Impact if left unchanged]
   - **Action:** [smallest safe fix]

### Should Fix
### Consider

## Not verified

- [Open question and what would settle it]

## Verdict

**[Approve / Approve with changes / Needs work / Blocked]**

[1-2 sentences of reasoning.]

**Merge Criteria:**
- [ ] [from Must Fix and Should Fix]
```

Omit sections with nothing in them, except Security and Performance, which always get an answer.

## Failure modes

PR not found: check the number and repo. Auth failure: `gh auth login`. Bare `#123` with no resolvable repo: ask for `owner/repo#123`. Nothing to review: say so rather than reviewing an empty diff.
