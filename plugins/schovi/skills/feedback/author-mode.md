# Author mode: reply to change requests

Someone requested changes on the user's PR, and the user pushed fixes. Reply to each open thread with what changed. Never resolve a thread: the user does that.

## 1. Fetch the open threads

Follow `../../references/pr-threads.md`.

## 2. Find what changed

```bash
gh pr view <PR> --json commits -q '.commits[].messageHeadline'   # commits on the PR
git log --oneline <base>..HEAD                                   # if working locally
git log -L<line>,<line>:<path> <base>..HEAD                      # history of a specific span
git diff <base>..HEAD -- <path>                                  # what the file looks like now
```

For each thread, look for a commit or diff that touches that file, and ideally that area.

## 3. Draft a reply per thread

Draft from evidence only. Never claim a fix that is not in the diff. Follow `../../references/writing.md`.

- **Clear evidence**: say what changed and cite the commit. `Extracted this into a guard clause in abc1234.`
- **The file changed, but the link to this comment is unclear**: describe the change without claiming more. `Reworked this block in abc1234. The validation now runs before the write.`
- **No evidence**: ask the user what to say for that thread

## 4. Preview, confirm, post

```
Replies for owner/repo#123 (you are the author) · 3 open threads

  src/auth.ts:42   @alice "check token expiry"
    → Added an expiry check before use in abc1234.   [commit abc1234]
  src/api/users.ts:15  @bob "n+1 query here"
    → Batched these into one query in def5678.       [commit def5678, thread outdated]
  src/config.ts:8  @alice "magic number"
    → (no change found, what should I say?)          [needs your input]

Post replies to the first two? Threads stay unresolved (resolve them yourself). (yes / edit / cancel)
```

Wait for the go-ahead, then post. Under `--auto`, post the replies that have evidence right away. Leave the "needs your input" threads unposted and list them in the report.

Report what landed, and say that the threads are still unresolved.
