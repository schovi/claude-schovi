#!/usr/bin/env python3
"""MCP server that lets Claude Code and Codex run each other as subagents.

Each task is a detached CLI process that logs its events to disk, so it outlives the session that started it.
"""
import json
import os
import re
import secrets
import shutil
import signal
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime
from pathlib import Path

HOME = Path.home()
STATE = Path(os.environ.get("TANDEM_STATE") or HOME / ".local/state/tandem")
IS_CHILD = "TANDEM_CHILD" in os.environ
DAY = 86400

VERSION = json.loads((Path(__file__).parent.parent / ".claude-plugin/plugin.json").read_text())["version"]

NAMES = {"claude": "Claude", "codex": "Codex"}
OTHER = {"claude": "codex", "codex": "claude"}
# The name that each client sends in `initialize`.
CLIENTS = {"claude-code": "claude", "codex-mcp-client": "codex"}
NETWORK = {
    "claude": "Read-only covers files only: a Claude task can still use the network and the connectors of the user, so say in the prompt what it must not send or post.",
    "codex": "A read-only Codex task has no network in its shell. Save remote content, such as a PR diff, to a file and pass the path.",
}
INSTRUCTIONS = """Runs {target} as a subagent, with its own context and usage limit.
Use it when the user asks for {target}, for a second opinion from another model family, or to hand over heavy, well-specified work.
It sees nothing of this session: give it a self-contained prompt with paths, constraints, and what to return.
Skip it for small questions. Each task costs about 20,000 input tokens to start.
Tasks are read-only unless you set `write`. No task can commit. Check its claims and its diff before you rely on them."""


class TandemError(Exception):
    pass


# --- Models and usage limits ---


def launcher(agent):
    """A user who starts the CLI through a script names it here, so that a task gets the same setup."""
    return os.environ.get(f"TANDEM_{agent.upper()}")


def binary(agent):
    path = launcher(agent) or shutil.which(agent) or str(HOME / ".local/bin" / agent)
    if not os.access(path, os.X_OK):
        raise TandemError(f"Cannot run {agent}: {path} is missing or not executable.")
    return path


def child_environment():
    # REX_*: a started agent would otherwise rename the terminal session of the user.
    parent_only = {"CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_SSE_PORT", "CLAUDE_EFFORT"}
    if launcher("claude"):
        # The script sets these for the directory of this session, and a task can run in another one.
        parent_only |= {"ENABLE_CLAUDEAI_MCP_SERVERS", "CLAUDE_CODE_DISABLE_ARTIFACT"}
    environment = {k: v for k, v in os.environ.items() if k not in parent_only and not k.startswith("REX_")}
    environment.update(TANDEM_CHILD="1", GIT_OPTIONAL_LOCKS="0")
    return environment


def converse(command, exchanges):
    """Sends each message to a JSON-lines process and returns the reply that its matcher accepts."""
    STATE.mkdir(parents=True, exist_ok=True, mode=0o700)
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                               text=True, env=child_environment(), cwd=STATE)
    timer = threading.Timer(20, process.kill)
    timer.start()
    replies = []
    try:
        for message, matches in exchanges:
            process.stdin.write(json.dumps(message) + "\n")
            process.stdin.flush()
            if matches:
                replies.append(next(reply for reply in map(json.loads, process.stdout) if matches(reply)))
    except (StopIteration, OSError):
        raise TandemError(f"{command[0]} did not answer.")
    finally:
        timer.cancel()
        process.kill()
        process.wait()
    return replies


def window(name, used, resets_at, length):
    return {"name": name, "used": round(used), "resets_at": resets_at, "length": length}


def newest_codex_models(models):
    """Keeps the highest version of each family: gpt-6.3-astra, not gpt-6.2-astra."""
    newest = {}
    for model in models:
        match = re.fullmatch(r"gpt-([\d.]+)-(.+)", model["id"])
        family = match.group(2) if match else model["id"]
        version = tuple(int(part) for part in match.group(1).split(".")) if match else ()
        if not model.get("hidden") and (family not in newest or version > newest[family][0]):
            newest[family] = (version, model)
    return [{"id": model["id"], "description": model.get("description", ""),
             "efforts": [level["reasoningEffort"] for level in model.get("supportedReasoningEfforts", [])]}
            for _, model in newest.values()]


def codex_info():
    answers = lambda number: lambda reply: reply.get("id") == number
    client = {"clientInfo": {"name": "tandem", "title": "tandem", "version": "1"}}
    _, models, limits = converse([binary("codex"), "app-server"], [
        ({"id": 1, "method": "initialize", "params": client}, answers(1)),
        ({"method": "initialized"}, None),
        ({"id": 2, "method": "model/list", "params": {}}, answers(2)),
        ({"id": 3, "method": "account/rateLimits/read", "params": None}, answers(3)),
    ])
    limits = limits.get("result", {}).get("rateLimits", {})
    windows = []
    for entry in (limits.get("primary"), limits.get("secondary")):
        if entry and entry.get("resetsAt") and entry.get("windowDurationMins"):
            length = entry["windowDurationMins"] * 60
            name = "weekly" if length == 7 * DAY else f"{length // 3600}-hour"
            windows.append(window(name, entry["usedPercent"], entry["resetsAt"], length))
    return {"models": newest_codex_models(models["result"]["data"]), "limits": windows}


def claude_info():
    ask = lambda subtype: ({"type": "control_request", "request_id": subtype, "request": {"subtype": subtype}},
                           lambda reply: reply.get("response", {}).get("request_id") == subtype)
    command = [binary("claude"), "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
               "--no-session-persistence"]
    start, usage = (reply["response"].get("response") or {} for reply in converse(command, [ask("initialize"), ask("get_usage")]))
    # The CLI marks older versions as overflow.
    models = [{"id": model["value"], "description": f"{model.get('displayName', '')}. {model.get('description', '')}",
               "efforts": model.get("supportedEffortLevels", [])}
              for model in start.get("models", []) if model["value"] != "default" and not model.get("overflow")]
    windows = []
    for key, entry in (usage.get("rate_limits") or {}).items():
        length = 5 * 3600 if key.startswith("five_hour") else 7 * DAY if key.startswith("seven_day") else None
        if length and entry and entry.get("resets_at") and entry.get("utilization") is not None:
            name = key.replace("five_hour", "5-hour").replace("seven_day", "weekly").replace("_", " ")
            windows.append(window(name, entry["utilization"], datetime.fromisoformat(entry["resets_at"]).timestamp(), length))
    return {"models": models, "limits": windows}


def info(max_age):
    cache = STATE / "info.json"
    try:
        if time.time() - cache.stat().st_mtime < max_age:
            return json.loads(cache.read_text())
    except (OSError, ValueError):
        pass
    found = {}

    def collect(agent, read):
        try:
            found[agent] = read()
        except Exception as error:
            found[agent] = {"models": [], "limits": [], "error": str(error) or type(error).__name__}

    threads = [threading.Thread(target=collect, args=pair) for pair in (("claude", claude_info), ("codex", codex_info))]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    if not any("error" in entry for entry in found.values()):
        write_json(cache, found)
    return found


def is_low(limit, now):
    """High usage alone is fine at the end of a window, so compare it with the time that has passed."""
    elapsed = 100 * (1 - (limit["resets_at"] - now) / limit["length"])
    return limit["resets_at"] > now and (limit["used"] >= 95 or (limit["used"] >= 75 and limit["used"] > elapsed))


def describe_limit(limit, now):
    left = max(0, limit["resets_at"] - now)
    remaining = f"{left / DAY:.1f} days" if left >= DAY else f"{left / 3600:.1f} hours"
    return f"{limit['used']}% of the {limit['name']} limit used, resets in {remaining}"


def limit_note(found, now):
    low = {agent: [describe_limit(limit, now) for limit in entry["limits"] if is_low(limit, now)] for agent, entry in found.items()}
    note = "\n".join(f"{NAMES[agent]} is running low: {'; '.join(limits)}." for agent, limits in low.items() if limits)
    tight = [agent for agent in low if low[agent]]
    if len(tight) == 1:
        other = OTHER[tight[0]]
        if found[other]["limits"]:
            note += f"\nPrefer {NAMES[other]} for heavy, well-specified work. Use {NAMES[tight[0]]} only where it is needed."
    return note


# --- Tasks ---


def write_json(path, value):
    temporary = path.with_name(f"{path.name}.{secrets.token_hex(4)}")
    temporary.write_text(json.dumps(value))
    temporary.replace(path)


def load(task_id):
    if not re.fullmatch(r"(claude|codex)-[0-9a-f]{8}", str(task_id)):
        raise TandemError(f"Not a task ID: {task_id}")
    try:
        return json.loads((STATE / task_id / "task.json").read_text())
    except OSError:
        raise TandemError(f"No task {task_id}.")


def turn_file(task, number, suffix):
    return STATE / task["id"] / f"turn-{number}.{suffix}"


def process_start(pid):
    """Identifies a process by its start time, because the system reuses process IDs."""
    output = subprocess.run(["ps", "-o", "stat=,lstart=", "-p", str(pid)], capture_output=True, text=True,
                            env={**os.environ, "LC_ALL": "C"}).stdout.split(None, 1)
    return output[1].strip() if len(output) == 2 and not output[0].startswith("Z") else None


def is_running(task):
    turn = task["turns"][-1]
    return turn["started"] is not None and process_start(turn["pid"]) == turn["started"]


SANDBOX_PROFILE = """(version 1)
(allow default)
(deny appleevent-send)
(deny file-write*)
(allow file-write* (subpath "/dev") (subpath "/private/tmp") (subpath (param "TEMP")))
{directory}
(allow file-write* (subpath (param "CLAUDE")) (regex (string-append "^" (param "HOME") "/\\\\.claude\\\\.json")))
(deny file-write* (literal (string-append (param "CLAUDE") "/settings.json")) (literal (string-append (param "CLAUDE") "/settings.local.json"))
  (literal (string-append (param "CLAUDE") "/CLAUDE.md")) (subpath (string-append (param "CLAUDE") "/hooks"))
  (subpath (string-append (param "CLAUDE") "/plugins")) (subpath (string-append (param "CLAUDE") "/skills"))
  (subpath (string-append (param "CLAUDE") "/agents")) (subpath (string-append (param "CLAUDE") "/commands")))
"""


def sandboxed(command, directory, write):
    """Gives Claude the file limits that Codex enforces by itself: read-only, or this directory without .git."""
    if sys.platform != "darwin":
        raise TandemError("Claude tasks need the macOS sandbox.")
    rule = '(allow file-write* (subpath (param "DIRECTORY")))\n(deny file-write* (subpath (string-append (param "DIRECTORY") "/.git")))' \
        if write else '(deny file-write* (subpath (param "DIRECTORY")))'
    parameters = {"HOME": HOME.resolve(), "CLAUDE": (HOME / ".claude").resolve(), "DIRECTORY": directory,
                  "TEMP": Path(os.environ.get("TMPDIR") or "/tmp").resolve()}
    return ["/usr/bin/sandbox-exec", "-p", SANDBOX_PROFILE.replace("{directory}", rule),
            *(f"-D{name}={value}" for name, value in parameters.items()), *command]


def build_command(task, write):
    options = ["--model", task["model"]] if task["model"] else []
    if task["agent"] == "claude":
        options += ["--effort", task["effort"]] if task["effort"] else []
        session = ["--resume" if task["turns"] else "--session-id", task["session"]]
        return sandboxed([binary("claude"), "-p", "--output-format", "stream-json", "--verbose", "--permission-mode", "auto",
                          *session, *options], task["directory"], write)
    options += ["-c", f'model_reasoning_effort="{task["effort"]}"'] if task["effort"] else []
    # `codex exec resume` has no --sandbox option.
    sandbox = "workspace-write" if write else "read-only"
    options += ["-c", f'sandbox_mode="{sandbox}"', "-c", 'approval_policy="never"', "--json", "--skip-git-repo-check"]
    return [binary("codex"), "exec", *(["resume", *options, task["session"]] if task["turns"] else options), "-"]


def run_turn(task, prompt, write):
    command = build_command(task, write)
    number = len(task["turns"]) + 1
    turn_file(task, number, "prompt").write_text(prompt)
    with open(turn_file(task, number, "prompt")) as source, open(turn_file(task, number, "jsonl"), "x") as events, \
            open(turn_file(task, number, "err"), "w") as errors:
        process = subprocess.Popen(command, stdin=source, stdout=events, stderr=errors, cwd=task["directory"],
                                   env=child_environment(), start_new_session=True)
    task["turns"].append({"pid": process.pid, "started": process_start(process.pid), "at": time.time(), "write": write})
    write_json(STATE / task["id"] / "task.json", task)


def as_text(content):
    if isinstance(content, list):
        return "\n".join(part.get("text", "") for part in content if isinstance(part, dict))
    return content if isinstance(content, str) else json.dumps(content)


def parse_events(agent, lines):
    session, answer, error, entries = None, None, None, []
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        kind = event.get("type")
        if agent == "codex":
            item = event.get("item") or {}
            if kind == "thread.started":
                session = event["thread_id"]
            elif kind in ("turn.failed", "error"):
                error = (event.get("error") or event).get("message")
            elif kind == "turn.completed":
                error = None
            elif kind == "item.completed" and item.get("type") == "agent_message":
                answer = item["text"]
                entries.append(("Agent", answer))
            elif kind == "item.completed" and item.get("type") == "command_execution":
                entries.append(("Command", item.get("command", "")))
                entries.append(("Output", item.get("aggregated_output", "")))
            elif kind == "item.completed" and item.get("type") != "reasoning":
                entries.append((item.get("type", "item"), json.dumps({k: v for k, v in item.items() if k not in ("id", "type")})))
        elif kind == "result":
            session, answer = event.get("session_id"), event.get("result")
            error = (answer or event.get("subtype")) if event.get("is_error") else None
        elif kind in ("assistant", "user") and isinstance(event["message"]["content"], list):
            for part in event["message"]["content"]:
                if part.get("type") == "text":
                    entries.append(("Agent" if kind == "assistant" else "User", part["text"]))
                elif part.get("type") == "tool_use":
                    entries.append((part["name"], json.dumps(part["input"])))
                elif part.get("type") == "tool_result":
                    entries.append(("Output", as_text(part.get("content") or "")))
    return {"session": session, "answer": answer, "error": error, "entries": entries}


def parse_turn(task, number):
    with open(turn_file(task, number, "jsonl"), errors="replace") as lines:
        return parse_events(task["agent"], lines)


def state_of(task):
    """Returns the state and the text of the last turn. A turn ends when its process ends."""
    if is_running(task):
        return "running", ""
    number = len(task["turns"])
    result = parse_turn(task, number)
    if task["turns"][-1].get("stopped"):
        return "stopped", result["answer"] or ""
    if result["answer"] is not None and not result["error"]:
        return "done", result["answer"]
    errors = turn_file(task, number, "err").read_text(errors="replace")[-2000:].strip()
    return "failed", result["error"] or errors or "The agent ended without an answer."


def report(task):
    state, text = state_of(task)
    settings = "/".join(filter(None, (task["model"] or "default model", task["effort"])))
    access = "write" if task["turns"][-1]["write"] else "read-only"
    return f"[{task['id']} | {state} | {settings} | {access}]" + (f"\n\n{text}" if text else "")


# --- Tools ---


def with_note(text):
    note = limit_note(info(DAY), time.time())
    return f"{text}\n\n{note}" if note else text


def wait(tasks, timeout_seconds=600):
    deadline = time.time() + min(timeout_seconds, 3000)
    found = [load(task_id) for task_id in tasks]
    while time.time() < deadline and any(is_running(task) for task in found):
        time.sleep(0.5)
    text = "\n\n---\n\n".join(report(task) for task in found)
    if any(is_running(task) for task in found):
        text += "\n\nStill running. Call `wait` again to collect the answer."
    return with_note(text)


def started(task, background, timeout_seconds):
    if background:
        return f"Started {task['id']}. Collect the answer with `wait`."
    return wait([task["id"]], timeout_seconds)


def check_choice(agent, model, effort):
    if not (model or effort):
        return
    models = info(DAY)[agent]["models"]
    chosen = [entry for entry in models if entry["id"] == model] if model else models
    if models and not chosen:
        raise TandemError(f"Unknown {agent} model {model}. Choose one of: {', '.join(entry['id'] for entry in models)}")
    if effort and models and not any(effort in entry["efforts"] for entry in chosen):
        raise TandemError(f"Unknown effort {effort}. Choose one of: {', '.join(chosen[0]['efforts'])}")


def start(agent, prompt, directory, model=None, effort=None, write=False, background=False, timeout_seconds=600):
    if agent not in ("claude", "codex"):
        raise TandemError("agent must be claude or codex.")
    path = Path(directory).expanduser()
    if not path.is_absolute() or not path.is_dir():
        raise TandemError(f"directory must be an existing absolute path: {directory}")
    check_choice(agent, model, effort)
    task = {"id": f"{agent}-{secrets.token_hex(4)}", "agent": agent, "model": model, "effort": effort, "turns": [],
            "directory": str(path.resolve()), "session": str(uuid.uuid4()) if agent == "claude" else None, "title": prompt.strip()[:80]}
    # shortcut: tasks stay on disk until you delete the folder, add an age limit when it grows
    (STATE / task["id"]).mkdir(parents=True, mode=0o700)
    run_turn(task, prompt, write)
    return started(task, background, timeout_seconds)


def send(task, prompt, write=None, background=False, timeout_seconds=600):
    task = load(task)
    if is_running(task):
        raise TandemError(f"{task['id']} is still running. Call `wait` or `stop` first.")
    task["session"] = task["session"] or parse_turn(task, 1)["session"]
    if not task["session"]:
        raise TandemError(f"{task['id']} never started a session. Start a new task.")
    run_turn(task, prompt, task["turns"][-1]["write"] if write is None else write)
    return started(task, background, timeout_seconds)


def shorten(text, limit):
    return text if len(text) <= limit else f"{text[:limit]}\n[{len(text) - limit} more characters]"


def read(task, conversation=False):
    task = load(task)
    if not conversation:
        return report(task)
    parts = []
    for number in range(1, len(task["turns"]) + 1):
        parts.append(f"## Prompt {number}\n\n{turn_file(task, number, 'prompt').read_text()}")
        parts += [f"### {role}\n\n{text if role == 'Agent' else shorten(text, 1500)}" for role, text in parse_turn(task, number)["entries"]]
    text = "\n\n".join(parts)
    path = STATE / task["id"] / "conversation.md"
    path.write_text(text)
    if len(text) > 40000:
        text = f"[Showing the last 40,000 characters. The rest is in {path}]\n\n{text[-40000:]}"
    return f"{report(task).splitlines()[0]}\n\n{text}"


def model_lines(entry):
    return [f"- {model['id']} ({', '.join(model['efforts'])}): {model['description']}" for model in entry["models"]]


def status():
    now, found, lines = time.time(), info(300), []
    for agent, entry in found.items():
        lines.append(f"## {agent}")
        lines += [f"Not available: {entry['error']}"] if "error" in entry else []
        lines += [f"- Runs with: {binary(agent)}"] if launcher(agent) else []
        lines += model_lines(entry)
        lines += [f"- Usage: {describe_limit(limit, now)}" for limit in entry["limits"]]
    recent = sorted(STATE.glob("*/task.json"), key=lambda path: path.stat().st_mtime, reverse=True)[:10]
    lines += ["## Recent tasks"] + [f"- {task['id']} | {state_of(task)[0]} | {task['directory']} | {task['title']!r}"
                                    for task in (json.loads(path.read_text()) for path in recent)]
    note = limit_note(found, now)
    return "\n".join(lines + ([f"\n{note}"] if note else []))


def stop(task):
    task = load(task)
    if not is_running(task):
        return report(task)
    task["turns"][-1]["stopped"] = True
    write_json(STATE / task["id"] / "task.json", task)
    for number in (signal.SIGTERM, signal.SIGKILL):
        # macOS refuses to signal a group whose processes have all ended.
        if not is_running(task):
            break
        os.killpg(task["turns"][-1]["pid"], number)
        deadline = time.time() + 5
        while time.time() < deadline and is_running(task):
            time.sleep(0.2)
    return report(task)


def field(kind, description, **extra):
    return {"type": kind, "description": description, **extra}


PROMPT = field("string", "Self-contained task: context, paths, constraints, and what the final answer must contain. Only the final answer comes back.")
BACKGROUND = field("boolean", "Return at once with the task ID. Collect the answer with `wait`. Default: false.")
TIMEOUT = field("integer", "Seconds to wait before returning. The task keeps running. Default: 600, maximum: 3000.")
TASK = field("string", "Task ID, for example codex-1a2b3c4d.")

TOOLS = {
    "start": (start, "Give a task to Claude or Codex in a new session, and return its final answer.", {
        "agent": field("string", "Which agent runs the task.", enum=["claude", "codex"]), "prompt": PROMPT,
        "directory": field("string", "Absolute path of the folder it works in."),
        "model": field("string", "Model ID from `status`. Default: the CLI's own default."),
        "effort": field("string", "Effort from `status`. Default: the CLI's own default."),
        "write": field("boolean", "Allow file changes in `directory`. Default: false, read-only."),
        "background": BACKGROUND, "timeout_seconds": TIMEOUT}, ["agent", "prompt", "directory"], False),
    "send": (send, "Send a follow-up to a finished task. The agent keeps its whole conversation.", {
        "task": TASK, "prompt": field("string", "The follow-up. Send only what is new."),
        "write": field("boolean", "Change the file access for this turn. Default: the same as before."),
        "background": BACKGROUND, "timeout_seconds": TIMEOUT}, ["task", "prompt"], False),
    "wait": (wait, "Wait until all given tasks finish, and return their final answers.", {
        "tasks": field("array", "Task IDs.", items={"type": "string"}, minItems=1), "timeout_seconds": TIMEOUT}, ["tasks"], True),
    "read": (read, "Read the final answer of a task, or its whole conversation. Also works while it runs.", {
        "task": TASK, "conversation": field("boolean", "Return every prompt, message, command, and output. Default: false.")}, ["task"], True),
    "status": (status, "List the current models and efforts, the usage limits of both agents, and recent tasks.", {}, [], True),
    "stop": (stop, "Stop a running task.", {"task": TASK}, ["task"], False),
}


# --- MCP over stdio ---


caller = None  # Set by `initialize`. Stays None for an unknown client, which then chooses the agent itself.


def instructions():
    other = OTHER.get(caller)
    lines = [INSTRUCTIONS.format(target=NAMES.get(other, "Claude or Codex"))]
    if other:
        lines += [NETWORK[other], f"For a subagent that runs {NAMES[caller]}, use your native subagents."]
    return "\n".join(lines + ([limit_note(info(3600), time.time())])).strip()


def tool_definitions():
    other = OTHER.get(caller)
    definitions = []
    for name, (_, description, fields, required, read_only) in TOOLS.items():
        if name == "start" and other:
            description = description.replace("Claude or Codex", NAMES[other])
            models = "\n".join(model_lines(info(DAY)[other]))
            model = field("string", f"{NAMES[other]} model ID. Default: the CLI's own default. Models, with their efforts:\n{models}")
            fields = {**{key: value for key, value in fields.items() if key != "agent"}, "model": model,
                      "effort": field("string", "An effort that the model supports. Default: the CLI's own default.")}
            required = [key for key in required if key != "agent"]
        definitions.append({"name": name, "description": description, "annotations": {"readOnlyHint": read_only},
                            "inputSchema": {"type": "object", "properties": fields, "required": required, "additionalProperties": False}})
    return definitions


def handle(method, params):
    global caller
    if method == "initialize":
        caller = CLIENTS.get(params.get("clientInfo", {}).get("name"))
        return {"protocolVersion": params.get("protocolVersion", "2025-06-18"), "capabilities": {"tools": {}},
                "serverInfo": {"name": "tandem", "version": VERSION}, "instructions": "" if IS_CHILD else instructions()}
    if method == "tools/list":
        # An agent that tandem started must not start more agents.
        return {"tools": [] if IS_CHILD else tool_definitions()}
    if method == "tools/call":
        try:
            if IS_CHILD or params.get("name") not in TOOLS:
                raise TandemError("This tool is not available.")
            arguments = params.get("arguments") or {}
            if params["name"] == "start" and caller:
                arguments = {"agent": OTHER[caller], **arguments}
            text, failed = TOOLS[params["name"]][0](**arguments), False
        except (TandemError, TypeError, OSError) as error:
            text, failed = str(error), True
        return {"content": [{"type": "text", "text": text}], "isError": failed}
    return {} if method == "ping" else None


def serve():
    lock = threading.Lock()

    def respond(request):
        try:
            result = handle(request.get("method"), request.get("params") or {})
            body = {"result": result} if result is not None else {"error": {"code": -32601, "message": "Method not found"}}
        except Exception as error:
            body = {"error": {"code": -32603, "message": f"{type(error).__name__}: {error}"}}
        with lock:
            print(json.dumps({"jsonrpc": "2.0", "id": request["id"], **body}), flush=True)

    for line in sys.stdin:
        request = json.loads(line)
        if "id" in request and "method" in request:
            # `wait` blocks for minutes, and other calls must still get an answer.
            threading.Thread(target=respond, args=(request,), daemon=True).start()


if __name__ == "__main__":
    serve()
