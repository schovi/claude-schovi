---
name: address
description: "Drive an open GitHub PR to green: fetch it, triage every unresolved review comment (fix it, decline it with evidence-backed reasoning when it's a false positive or low-value nit, or defer it to a human when it needs a decision) and diagnose every failing CI job, then (after you approve, or automatically with --auto) implement, push, reply to each thread with what changed or why not, and resolve the ones you addressed. Also handles several related PRs or a `gh stack` in one run. Use when the user says \"/schovi:address\", \"address the PR comments\", \"resolve the review comments\", \"fix the failing CI and respond\", \"handle the review feedback on #123\", or points at a PR and asks to work through its open feedback. Previews the plan and waits for confirmation before changing code, unless --auto is given or the invocation says to skip approval (\"auto\", \"just do it\", \"don't ask\"). Uses /schovi:publish to commit, push, and rewrite the PR description for the behaviour that changed."
disable-model-invocation: false
user-invocable: true
---

# Address Skill

Takes an open PR from "has feedback / red CI" to "addressed and green":

1. **Open review comments**: fix, decline with a reason, or leave for a human. Then reply, and resolve what you addressed.
2. **Failing CI jobs**: read the failing logs, diagnose, and fix in the same pass.
3. **PR description**: `/schovi:publish` rewrites it after the push. This skill never edits the PR body directly.

Do the work inline. Delegate only what's genuinely too big for this context: a CI log dump, or a wide investigation across many files. The plan, the approval gate, and the thread replies always stay here.

## Codex Compatibility

Subagent spawns (`Agent` tool) are Claude-native. In Codex, do the exploration and implementation inline in the current session instead, and treat `/schovi:publish` as `use $publish`. Everything else (the `gh` commands, the approval gate, the reply-and-resolve flow) is tool-neutral.

## Trigger

`/schovi:address [PR...] [--auto]`

- `PR`: one or more of a PR URL, `#123`, `owner/repo#123`, or nothing (defaults to the PR for the current branch).
- `--auto`: skip the approval gate and run the whole loop unattended. Any waiver in the invocation counts the same: "auto", "just do it", "no need to ask", "skip approval", "don't wait for me". Don't ask to confirm the waiver.

## Workflow

### Phase 1 — Resolve the PR and check out its branch

Determine `OWNER/REPO` and `NUMBER`:

```bash
# number-only input: derive repo from origin
git remote get-url origin | grep -oE 'github\.com[:/][^/]+/[^/.]+' | sed -E 's#github\.com[:/]##'
# no input: PR for the current branch
gh pr view --json number,url >/dev/null 2>&1
```

Fetch identity and state (one call):

```bash
gh pr view <PR> --json number,url,title,state,isDraft,author,baseRefName,headRefName,headRefOid,mergeable,mergeStateStatus
```

Then get onto the head branch so fixes land on the PR:

```bash
git fetch origin
git checkout <headRefName> && git pull --ff-only origin <headRefName>
git status --porcelain   # must be empty before touching code
```

Stop and ask if: the PR is closed/merged, the working tree is dirty, or you cannot check out the head branch (e.g. a fork you can't push to). Do not force anything.

### Phase 2 — Gather the work items

**Unresolved review threads:** list them with `../../references/pr-threads.md`. Also pull change-request reviews for their summary bodies:

```bash
gh pr view <PR> --json reviews,comments
```

**Failing CI jobs:**

```bash
gh pr checks <PR> --json name,state,bucket,workflow,link
```

For each `bucket == "fail"`, read the failing logs. Delegate this if a log is large enough to swamp the context; otherwise read it here:

```bash
gh run view <run-id> --log-failed      # run-id from the check `link`, or `gh run list --branch <headRefName>`
```

If there are zero unresolved threads and zero failing checks, say so and stop. Nothing to address.

### Phase 3 — Triage, diagnose, and propose (no code changes yet)

First judge each review thread against the actual code, then decide its outcome. Don't reflexively fix — a wrong decline is worse than a fixed nit, and blindly applying a bad suggestion is worse than both.

- **FIX** — valid and actionable. Work out the concrete change.
- **DECLINE** — false positive, already handled, or a low-value nit that fights a repo convention. No code change; reply with the evidence-backed reason, then resolve. Only decline when you can point at the code or convention that proves it. If you're guessing, it's a SKIP, not a DECLINE.
- **SKIP** — needs a product/design decision, is genuinely ambiguous, or is out of scope. No code change; reply with the open question and leave it unresolved for a human.

For each thread, read the code at `path:line` and enough around it to judge the comment, then settle on FIX / DECLINE / SKIP, the concrete change if there is one, and a reply that explains the reasoning — enough that a review bot or a human learns from it, not just "done". That's a couple of reads per thread; do it here.

For CI failures, work back from `--log-failed` to the root cause, not the symptom (a shared-function guard beats N caller patches). Delegate only when the investigation spans more files than you can hold alongside the rest of the triage.

If a comment is a GitHub **suggested change** (```suggestion block), applying it verbatim is the fix — but still sanity-check it against the code. A wrong suggestion is a DECLINE with the reason, not a rubber-stamp.

Present a single consolidated plan and stop:

```
PR #<n>: <title>   (<X> threads, <Y> failing checks)

REVIEW COMMENTS
  FIX (change code, reply, resolve)
    1. <path>:<line>  @<author>: "<comment excerpt>"
       fix:   <one line>
       reply: "<what changed and why>"
  DECLINE (no change, reply with evidence, resolve)
    2. <path>:<line>  @<author>: "<comment excerpt>"
       reply: "<why this needs no change, with the code or convention>"
  SKIP (no change, reply, left unresolved for a human)
    3. <path>:<line>: <why: needs a product decision / ambiguous / out of scope>
CI FAILURES
  A. <check name> (<workflow>)
     cause: <one line>
     fix:   <one line>

Description: will be regenerated via /schovi:publish after push.
```

### Phase 4 — Approval gate

Under `--auto`: print the plan, note that you're running unattended, and go straight to Phase 5 in the same turn.

Otherwise wait for explicit `yes` / `edit` / `cancel`. On `edit`, revise and re-show. Never change code in the same turn you present the plan.

### Phase 5 — Implement and validate

Make the changes. Then run the repo's own validation, and fix what you broke before moving on:

```bash
# use whatever the repo defines; discover, don't assume
cat package.json 2>/dev/null; ls Makefile justfile 2>/dev/null
```

A FIX that fails validation or doesn't land drops to SKIP with the reason.

### Phase 6 — Commit, push, and rewrite the description

Hand the whole commit → push → description step to publish (it auto-commits, pushes with `-u`, and regenerates the description in UPDATE mode):

```
/schovi:publish <PR>
```

Confirm the push landed before Phase 7 (`git ls-remote --heads origin <headRefName>` matches local `HEAD`). CI re-runs automatically on the new commit.

### Phase 7 — Reply and resolve

Reply on every triaged thread with the reply command in `../../references/pr-threads.md`. Follow `../../references/writing.md`: the change or the reason first.

| Outcome | Reply | Resolve |
|---|---|---|
| FIX, pushed and validated | `Fixed in <sha>: <what changed and why>.` | yes |
| DECLINE | Why no change is needed, citing the code or convention | yes |
| SKIP | The open question: `Left open: needs a product decision on X.` | **no**, a human decides |

```bash
gh api graphql -f query='
mutation($threadId:ID!){
  resolveReviewThread(input:{threadId:$threadId}){ thread{ isResolved } }
}' -F threadId=<thread id>
```

For CI: after the push, re-check and report:

```bash
gh pr checks <PR> --json name,state,bucket --jq '[.[]|select(.bucket=="fail")]'
```

If checks are still running, say so; don't block waiting unless the user asked.

### Phase 8 — Report

Short summary: threads resolved (with links), CI status (was → now), items skipped and why, and that the description was rewritten. Nothing verbose.

## Several PRs or a stack

1. Run Phases 1 to 3 for each related PR. Skip a PR that has nothing to address. For a stack, get the branches with `gh stack checkout <PR>`, because `gh stack` commands need the stack to be tracked locally.
2. Present one plan. The Phase 4 gate applies once, to the whole plan.
3. Finish one PR at a time, from the bottom of the stack up. A ready PR never waits for the rest:
   - Check out its branch. Fix each issue in the PR that owns it.
   - Validate against its actual base branch.
   - Publish, reply, and resolve (Phases 6 and 7).
   - In a stack, move the PRs above onto the fix: `gh stack rebase --upstack --no-trunk`, then `gh stack push`. The published branch keeps its commits.

Never merge, unless the user asked for it.

## Error Handling

- **No PR for the branch / bad PR ref** → ask for an explicit PR reference.
- **Fork you can't push to** → stop; offer to output the fixes as a patch/text instead.
- **Push fails** → surface publish's error; do not reply to or resolve any thread (nothing shipped).
- **CI failure is infra/flaky, not the code** → say so, re-run once (`gh run rerun <run-id> --failed`), don't invent a code fix.
