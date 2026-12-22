---
name: debug
description: "Deep root cause analysis with fix proposal. Use when the user says \"/schovi:debug\", \"debug this issue\", \"find the root cause\", or \"investigate this bug\", with a ticket key, GitHub issue/PR, observability or any other source URL, error description, or stack trace file. Returns problem summary, root cause, fix proposal, testing strategy, and rollout plan."
disable-model-invocation: false
user-invocable: true
---

# Debug Skill

Structured debugging: parse a problem reference, trace the root cause in this context, present the fix proposal.

Conversational observability questions ("what's the error rate of X?", a pasted Datadog URL with no debug request) belong to the `datadog-auto-detector` skill, not this one.

Codex: when a named analyzer subagent is unavailable, follow the matching `../../agents/<name>/AGENT.md` directly.

Take one argument: a ticket key, GitHub PR or issue, any other URL, a file with an error log or stack trace, or an error description. If none is given, ask for one.

## 1. Get the problem

Classify the reference and fetch what you need:

| Reference | Action |
|---|---|
| Ticket key (`PROJ-123`) | `schovi:jira-analyzer:jira-analyzer` |
| Datadog URL | `schovi:datadog-analyzer:datadog-analyzer` |
| GitHub PR or issue | `schovi:gh-pr-reviewer:gh-pr-reviewer` |
| Any other URL | the MCP server owning that host, else WebFetch |
| Error text, stack trace, file path | read it directly |

`../../references/sources.md` has the full resolution rules: how to turn a bare ticket key into a URL without guessing a host, and how to match an arbitrary URL to a connected MCP server.

Pull out the error, the stack trace, how it reproduces, and how bad it is. If the fetch fails, work from the reference text and say in the output that external context was unavailable.

## 2. Find the root cause

Read the code and trace it yourself. Start where the stack trace lands, work backwards to where the bad state originated, and keep going until you can name the actual cause rather than the place it surfaced.

What you're after:

- **Where it breaks and why**: the line, and the immediate cause (null, wrong type, missing guard, wrong branch)
- **How execution gets there**: entry point through to the failure, with `file:line` at each hop and a note on where the data goes wrong
- **The root cause**: not the symptom. Categorize it (logic, data, timing, integration, config) and say what condition triggers it and why nothing caught it earlier
- **Blast radius**: which other paths hit the same code, whether data can be corrupted, whether the error is handled anywhere
- **Where the fix goes**: `file:line`, what kind of change, and what else that change touches

Grep for every caller of the function you're proposing to change. A guard in the shared function usually beats a guard in each caller, and patching only the path in the report leaves the siblings broken.

Delegate only if the codebase is large enough that finding the relevant files is itself the hard part. One subagent, not a chain.

## 3. Present the proposal

Show it in the terminal, `file:line` throughout:

- **Problem**: what fails, for whom, how badly
- **Root cause**: category, the mechanism, the triggering condition, and the execution path that gets there
- **Fix**: location, the actual before/after code, and the side effects of applying it
- **Testing**: the specific cases that would have caught this, and how to confirm the fix
- **Rollout**: how it ships and how it rolls back, when that isn't obvious

If you could not establish the root cause, say that plainly and describe what you ruled out and what you'd need to go further. A confident wrong diagnosis costs more than an honest incomplete one.

## Example Usage

```bash
/schovi:debug PROJ-123                                   # from a tracker ticket
/schovi:debug https://app.datadoghq.com/apm/trace/abc123 # from an APM trace
/schovi:debug https://any/incident/or/doc/url            # from any other source
/schovi:debug https://github.com/owner/repo/issues/456   # from GitHub issue
/schovi:debug "NullPointerException in UserService.authenticate at line 123"
/schovi:debug ./error.log                                # from stack trace file
```
