"""Run: python3 plugins/tandem/server/test_tandem.py"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(tempfile.mkdtemp(prefix="tandem-test-", dir=Path.home() / ".cache")).resolve()
os.environ["TANDEM_STATE"] = str(ROOT / "state")
for name in ("TANDEM_CLAUDE", "TANDEM_CODEX", "TANDEM_CHILD"):
    os.environ.pop(name, None)
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import tandem  # noqa: E402

# Each fake answers with its prompt and its arguments, so a test can see what it got.
FAKE = """#!/usr/bin/env python3
import json, sys, time
prompt = sys.stdin.read()
if "sleep" in prompt: time.sleep(30)
if "crash" in prompt: sys.exit("boom")
answer = json.dumps({"prompt": prompt, "arguments": sys.argv[1:]})
"""
FAKES = {
    "claude": FAKE + 'print(json.dumps({"type": "result", "session_id": "s", "result": answer, "is_error": False}))\n',
    "codex": FAKE + 'print(json.dumps({"type": "thread.started", "thread_id": "thread-1"}))\n'
                    'print(json.dumps({"type": "item.completed", "item": {"type": "agent_message", "text": answer}}))\n',
}
NOW = 1_000_000


def limit(used, elapsed_percent):
    return {"name": "weekly", "used": used, "length": 1000, "resets_at": NOW + 1000 - 10 * elapsed_percent}


def answer_of(text):
    return json.loads(text.split("\n\n")[1])


class TandemTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (ROOT / "bin").mkdir()
        cls.project = ROOT / "project"
        (cls.project / ".git").mkdir(parents=True)
        for name, source in FAKES.items():
            (ROOT / "bin" / name).write_text(source)
            (ROOT / "bin" / name).chmod(0o755)
        os.environ["PATH"] = f"{ROOT / 'bin'}:{os.environ['PATH']}"
        model = {"id": "good", "description": "", "efforts": ["low", "high"]}
        tandem.STATE.mkdir()
        tandem.write_json(tandem.STATE / "info.json", {name: {"models": [model], "limits": []} for name in FAKES})

    @classmethod
    def tearDownClass(cls):
        subprocess.run(["rm", "-rf", str(ROOT)], check=True)

    def task_id(self, text):
        return tandem.re.search(r"(claude|codex)-[0-9a-f]{8}", text).group()

    def test_low_compares_usage_with_elapsed_time(self):
        expected = [(88, 38, True), (52, 75, False), (80, 90, False), (96, 99, True), (74, 10, False)]
        for used, elapsed, low in expected:
            self.assertEqual(tandem.is_low(limit(used, elapsed), NOW), low, (used, elapsed))

    def test_note_names_the_agent_with_room(self):
        note = tandem.limit_note({"codex": {"limits": [limit(88, 38)]}, "claude": {"limits": [limit(52, 75)]}}, NOW)
        self.assertIn("Codex is running low", note)
        self.assertIn("Prefer Claude", note)
        both = {name: {"limits": [limit(96, 10)]} for name in FAKES}
        self.assertNotIn("Prefer", tandem.limit_note(both, NOW))

    def test_note_does_not_prefer_an_agent_with_unknown_limits(self):
        note = tandem.limit_note({"codex": {"limits": [limit(88, 38)]}, "claude": {"limits": []}}, NOW)
        self.assertNotIn("Prefer", note)

    def test_keeps_the_newest_model_of_each_family(self):
        models = [{"id": name} for name in ("gpt-6.2-astra", "gpt-6.10-astra", "gpt-6-luna", "gpt-5.6-luna")]
        self.assertEqual([m["id"] for m in tandem.newest_codex_models(models)], ["gpt-6.10-astra", "gpt-6-luna"])

    def test_follow_up_keeps_the_session_and_read_shows_both_turns(self):
        for agent, resume in (("claude", "--resume"), ("codex", "resume")):
            first = tandem.start(agent, "one", str(self.project), model="good", effort="high")
            second = tandem.send(self.task_id(first), "two")
            self.assertEqual(answer_of(first)["prompt"], "one")
            self.assertNotIn(resume, answer_of(first)["arguments"])
            self.assertIn(resume, answer_of(second)["arguments"])
            self.assertIn("read-only", second)
            conversation = tandem.read(self.task_id(first), conversation=True)
            self.assertIn("## Prompt 1\n\none", conversation)
            self.assertIn("## Prompt 2\n\ntwo", conversation)

    def test_background_task_can_be_stopped(self):
        task = self.task_id(tandem.start("codex", "sleep", str(self.project), background=True))
        self.assertIn("| running |", tandem.wait([task], timeout_seconds=1))
        with self.assertRaisesRegex(tandem.TandemError, "still running"):
            tandem.send(task, "more")
        self.assertIn("| stopped |", tandem.stop(task))

    def test_failure_returns_the_error_output(self):
        text = tandem.start("codex", "crash", str(self.project))
        self.assertIn("| failed |", text)
        self.assertIn("boom", text)

    def test_each_client_sees_only_the_other_agent(self):
        self.addCleanup(setattr, tandem, "caller", None)
        for client, target, own in (("claude-code", "Codex", "Claude"), ("codex-mcp-client", "Claude", "Codex")):
            text = tandem.handle("initialize", {"clientInfo": {"name": client}})["instructions"]
            self.assertIn(f"Runs {target} as a subagent", text)
            self.assertIn(f"runs {own}, use your native", text)
            start = tandem.handle("tools/list", {})["tools"][0]
            self.assertNotIn("agent", start["inputSchema"]["properties"])
            self.assertNotIn(own, json.dumps(start))
            self.assertIn("- good (low, high)", start["inputSchema"]["properties"]["model"]["description"])
            call = {"name": "start", "arguments": {"prompt": "hi", "directory": str(self.project)}}
            self.assertIn(f"[{target.lower()}-", tandem.handle("tools/call", call)["content"][0]["text"])
        tandem.handle("initialize", {"clientInfo": {"name": "other"}})
        self.assertIn("agent", tandem.handle("tools/list", {})["tools"][0]["inputSchema"]["required"])

    def test_launcher_replaces_the_cli_and_gets_no_switches_of_this_session(self):
        script = ROOT / "launch"
        script.write_text('#!/bin/sh\necho "launcher ${ENABLE_CLAUDEAI_MCP_SERVERS-unset} $TANDEM_CHILD" >&2\nexit 1\n')
        script.chmod(0o755)
        with mock.patch.dict(os.environ, TANDEM_CLAUDE=str(script), ENABLE_CLAUDEAI_MCP_SERVERS="false"):
            self.assertIn("launcher unset 1", tandem.start("claude", "x", str(self.project)))
        with mock.patch.dict(os.environ, TANDEM_CODEX="/does/not/exist"):
            with self.assertRaisesRegex(tandem.TandemError, "/does/not/exist"):
                tandem.start("codex", "x", str(self.project))

    def test_rejects_bad_input(self):
        for arguments in ({"model": "old"}, {"effort": "huge"}, {"directory": "relative"}, {"directory": "/does/not/exist"}):
            with self.assertRaises(tandem.TandemError):
                tandem.start(**{"agent": "claude", "prompt": "x", "directory": str(self.project), **arguments})
        with self.assertRaises(tandem.TandemError):
            tandem.read("../../etc")

    def test_sandbox_limits_claude_to_the_allowed_files(self):
        cases = [("file", False, False), ("file", True, True), (".git/file", True, False), ("../outside", True, False)]
        for name, write, allowed in cases:
            target = self.project / name
            command = tandem.sandboxed(["/usr/bin/touch", str(target)], str(self.project), write)
            code = subprocess.run(command, capture_output=True).returncode
            self.assertEqual((code == 0, target.exists()), (allowed, allowed), (name, write))
        settings = Path.home() / ".claude" / "settings.json"
        command = tandem.sandboxed(["/bin/sh", "-c", f'test -w "{settings}"'], str(self.project), True)
        self.assertNotEqual(subprocess.run(command, capture_output=True).returncode, 0)

    def test_server_answers_while_a_task_runs_and_hides_tools_from_children(self):
        def talk(requests, **environment):
            server = subprocess.Popen([sys.executable, tandem.__file__], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                                      env={**os.environ, **environment})
            for number, (method, params) in enumerate(requests):
                server.stdin.write(json.dumps({"jsonrpc": "2.0", "id": number, "method": method, "params": params}) + "\n")
            server.stdin.flush()
            replies = [json.loads(server.stdout.readline()) for _ in requests]
            server.stdin.close()
            server.stdout.close()
            server.wait(5)
            return replies

        slow = {"name": "start", "arguments": {"agent": "codex", "prompt": "sleep", "directory": str(self.project), "timeout_seconds": 2}}
        begin = time.time()
        replies = talk([("tools/call", slow), ("tools/list", {})])
        self.assertEqual([reply["id"] for reply in replies], [1, 0])
        self.assertLess(time.time() - begin, 10)
        self.assertEqual(len(replies[0]["result"]["tools"]), 6)
        task = self.task_id(replies[1]["result"]["content"][0]["text"])
        self.assertTrue(tandem.is_running(tandem.load(task)), "a task must outlive the server")
        tandem.stop(task)
        self.assertEqual(talk([("tools/list", {})], TANDEM_CHILD="1")[0]["result"]["tools"], [])


if __name__ == "__main__":
    unittest.main()
