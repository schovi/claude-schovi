---
name: feedback
description: "Post feedback to a GitHub PR in either direction: as a reviewer (inline + general comments, optional Approve / Comment / Request-changes verdict), or as the author replying to change-request threads with what you changed. Use when the user says \"/schovi:feedback\", asks to \"post these comments to the PR\", \"send this review back\", \"reply to the review threads\", or \"I made the requested changes, respond on the PR\" — usually after /schovi:review or after pushing fixes. Previews and waits for confirmation before posting, unless --auto is given or the invocation says to skip approval (\"auto\", \"just post it\", \"don't ask\"); it replies to threads but never resolves them. With no PR link, writes the comments as text output instead."
disable-model-invocation: false
user-invocable: true
---

# Feedback Skill

Writes feedback to a GitHub PR in a short, human voice, previews it, and posts it. Two modes:

- **Reviewer**: you reviewed someone's PR. Post findings, or comments you dictate, as inline and general comments with an optional verdict. Usually follows `/schovi:review`.
- **Author**: someone requested changes on *your* PR and you pushed the fixes. Reply to each open thread with what changed.

Neither mode resolves threads. `/schovi:address` does that.

Casual PR mentions ("what is #123 about?") are not feedback requests. Answer them directly. Reviewing a PR belongs to `review`. This skill only writes feedback back.

## Trigger

`/schovi:feedback [PR] [--auto]`

`--auto` skips the confirmation and posts right after drafting. Any waiver in the invocation counts the same: "auto", "just post it", "no need to ask", "skip approval", "don't wait for me". Don't ask to confirm the waiver.

## Workflow

### Phase 1: Parse Input

**Mode:**
- **Author** when the user responds to feedback on their own PR: "reply to the review threads", "I made the requested changes, respond". Another signal: the user is the PR's author (`gh pr view <PR> --json author` vs `gh api user -q .login`) and it has open change-request threads. Read `author-mode.md` in this folder and follow it instead of the phases below.
- **Reviewer** otherwise.

When it's genuinely ambiguous ("reply to that thread" with no other signal), ask which one.

**Target PR** (first positional, optional):
- GitHub PR URL, `owner/repo#123`, or `#123`
- For bare `#123`: resolve repo from (1) conversation history, (2) `git remote get-url origin` in cwd, (3) ask the user
- **None given** → `OUTPUT_ONLY` mode (Phase 5b). Draft the comments and print them; do not post.

**Instructions** (free text, the way the user normally writes them):
- A selection of findings from the prior review: "do it for findings 1) 2) 4), skip 3)". Map numbers to the most recent review output in context.
- **Your own comments**: "add my comment on auth.ts:42: X", "also say from me: X". Anything the user dictates is theirs, with or without a review in context. Mark each comment `own` or `ai` here; Phase 3 keeps them apart.
- Tone / emphasis hints: "flag the optional ones", "5 is super important".
- Delivery override: default is a single batched review; honor "post them individually" / "just separate comments" → `INDIVIDUAL` mode.
- Verdict hint: "request changes", "approve", or none → see Phase 3.

Findings can come from any review output in context, not only `/schovi:review`. If there is no review in context and no dictated comments, ask what to post.

### Phase 2: Build the Comment Set

For each selected finding or dictated comment, classify it:

- **Inline** — it points at a specific `file:line` (or line range). Needs `path`, `line` (and `start_line` for a range), `side`.
- **General** — repo-wide, cross-file, or summary feedback. Goes in the review body (batched) or as a PR conversation comment (individual).
- **Thread reply** — the user is responding to an existing review comment ("reply to that thread about caching"). Needs the existing comment's `id`.

### Phase 2.5: Anchor Inline Comments

**Context first.** If the review output already gives a precise `file:line`, use it directly. No fetch.

**Fetch only if ambiguous or missing.** When a line is vague ("somewhere in the auth handler"), the file changed since review, or you are replying to a thread, fetch:

```bash
# PR identity and latest head commit (required for individual inline comments)
gh pr view <PR> --json number,headRefOid,headRepository,headRepositoryOwner

# The diff, to confirm a finding's line is actually part of the changeset
gh pr diff <PR>

# Existing review comments, to find the id to reply to
gh api repos/<owner>/<repo>/pulls/<number>/comments --paginate \
  -q '.[] | {id, path, line, user: .user.login, body: .body[0:80]}'
```

If the reply target isn't there, list the existing threads and ask which one.

Inline comments can only land on lines that appear in the PR diff. If a finding targets a line outside the diff, downgrade it to a general comment and say so in the preview. Never drop it silently.

`side` is `RIGHT` for added/changed lines (the common case) and `LEFT` for removed lines.

### Phase 3: Draft and Decide Delivery

**Voice**: read `../../references/writing.md` and follow it. On top of that:
- One thought per comment. Write as a peer leaving a quick note, not a report. Contractions are fine.
- **Optional / non-blocking** suggestions: say so in the sentence, naturally: "Not blocking, but you could..." / "Minor: ...". No rigid `nit:` prefix unless the user wants one.
- **Concrete code changes**: where the fix is a specific small edit, add a GitHub suggestion block so the author can apply it in one click:

  ````markdown
  Not blocking, but this reads cleaner as a guard clause:

  ```suggestion
  if (!user) return null;
  ```
  ````

  Only use a suggestion block when you know the exact replacement for those lines. Don't guess.

**Own vs AI comments.** A reader must see which comments the user wrote and which an AI drafted.
- **Own**: post in the user's words. Fix typos and grammar only, never rephrase or soften. No marker.
- **AI**: start the body with `🤖 `. Every AI comment carries it, also in `INDIVIDUAL` mode and in output-only text.

**General body** (reviewer mode): no praise, no recap of what the PR does.
- The AI part opens with a disclosure and the outcome. Then only AI findings with no line to anchor to.
- The user's own general comments come after it, as a separate paragraph, unmarked.
- With no AI comments at all, drop the disclosure. The body is the user's text only.

```
🤖 AI-assisted review: mechanical pass over the diff (correctness, security, performance), not a product or domain read. 2 optional notes inline, nothing blocks merge.

Let's ship this behind the flag first, then flip it after the demo.
```

**Delivery mode** (default `BATCHED`, unless the user asked for individual):
- `BATCHED` — all inline + general feedback in one review object, one notification, carries the verdict. Preferred.
- `INDIVIDUAL` — each comment posted on its own. A verdict, if any, still goes through a final review submission (GitHub attaches verdicts only to reviews).

**Verdict** (only for the review object). The user's explicit verdict always wins. Without one:
- Own comments count with the weight the user gives them; unstated means optional.
- **No findings, or only optional ones** (Consider, Minor, Not blocking) → `APPROVE`. Low-priority notes never hold a PR.
- **Any Must Fix or Should Fix** → the user decides. Propose `COMMENT` in the preview and ask which verdict to send. Under `--auto`, send `COMMENT`.
- Never pick `REQUEST_CHANGES` on your own.

### Phase 4: Preview and Confirm

Posting to a PR is outward-facing and hard to undo. Show the full draft and wait for an explicit go-ahead. Never post in the same turn as drafting.

Under `--auto`: print the same draft as a record, then go straight to Phase 5 in the same turn. The verdict rule from Phase 3 still holds.

```
Feedback for owner/repo#123  ·  mode: batched  ·  verdict: REQUEST_CHANGES (you asked)

Inline (3)
  src/auth.ts:42        [ai]  🤖 Token isn't checked for expiry before use.
  src/auth.ts:88        [ai]  🤖 Minor: this branch is unreachable, drop it. [suggestion]
  src/api/users.ts:15   [own] Reply → thread "n+1 query" (replying to @alice)

General (2)
  [ai]  🤖 AI-assisted review: mechanical pass over the diff, not a product read. Two auth gaps block merge, the rest is optional.
  [own] Let's ship this behind the flag first.

Skipped: finding 3 (out of diff, can't inline) → folded into general comment.

Post this? (yes / edit / cancel)
```

If the user edits, revise and show the preview again. Only proceed on a clear yes.

### Phase 5: Post

Resolve `<owner>`, `<repo>`, `<number>` from the PR target.

**Batched review** (inline + body + verdict in one call):

```bash
gh api repos/<owner>/<repo>/pulls/<number>/reviews --input - <<'EOF'
{
  "event": "REQUEST_CHANGES",
  "body": "🤖 AI-assisted review: mechanical pass over the diff, not a product read. Two auth gaps block merge, the rest is optional.",
  "comments": [
    { "path": "src/auth.ts", "line": 42, "side": "RIGHT",
      "body": "🤖 Token isn't checked for expiry before use." },
    { "path": "src/auth.ts", "start_line": 85, "line": 88, "side": "RIGHT",
      "body": "🤖 Minor: this branch is unreachable.\n\n```suggestion\n  return null;\n```" }
  ]
}
EOF
```

`event` is `COMMENT`, `REQUEST_CHANGES`, or `APPROVE`. Omit `comments` for a body-only review. A range uses `start_line` + `line`.

**Individual mode** — post each comment on its own, then submit the verdict (if any) as a final body-only review:

```bash
# One inline comment (needs the head commit SHA)
gh api repos/<owner>/<repo>/pulls/<number>/comments --input - <<'EOF'
{ "path": "src/auth.ts", "line": 42, "side": "RIGHT",
  "commit_id": "<headRefOid>", "body": "🤖 Token isn't checked for expiry before use." }
EOF

# A general conversation comment (no verdict)
gh pr comment <PR> --body "🤖 AI-assisted review: mechanical pass over the diff. See inline notes."

# The verdict, when requested
gh api repos/<owner>/<repo>/pulls/<number>/reviews --input - <<'EOF'
{ "event": "REQUEST_CHANGES", "body": "Auth gaps below block merge." }
EOF
```

**Reply to an existing thread:**

```bash
gh api repos/<owner>/<repo>/pulls/<number>/comments/<comment_id>/replies \
  -f body="Switched to a single batched query in abc1234."
```

After posting, show what landed:

```
Posted to owner/repo#123 — REQUEST_CHANGES, 2 inline + 1 general.
https://github.com/owner/repo/pull/123
```

### Phase 5b: Output-only (no PR given)

Print the drafted comments grouped by inline / general / replies, each with its `file:line`, optional/blocking flag, and `own`/`ai` source, in the same voice they'd be posted in. The user can paste them or re-run with a PR link. Nothing is sent.

## Example Usage

Reviewer mode, in the user's own words after a review:

```
/schovi:feedback #123
Inline where it maps to a line, general otherwise. Short, human, flag the
optional ones. Do findings 1) 2) 4) — 5 is super important — and request changes.
```

Mixing in your own comments (posted in your words, no 🤖):

```
/schovi:feedback #123
Findings 1) and 3). Add my comment on api.ts:20: "we already have a retry
helper in lib/http, use that". General from me: ship behind the flag first.
```
