#!/usr/bin/env python3
"""Automated unit & integration tests for AgentBox."""
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
BIN = REPO / "bin"


class AgentBoxTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.state = self.root / "state"
        self.state.mkdir()
        self.env = os.environ.copy()
        self.env["AGENTBOX_STATE_DIR"] = str(self.state)

    def tearDown(self):
        self.tmp.cleanup()

    def test_heavy_serializes_and_reports_status(self):
        r_idle = subprocess.run([str(BIN / "heavy"), "--status"], env=self.env, capture_output=True, text=True)
        self.assertEqual(r_idle.returncode, 0)
        self.assertIn("idle", r_idle.stdout)

        r_run = subprocess.run([str(BIN / "heavy"), "echo", "hello-heavy"], env=self.env, capture_output=True, text=True)
        self.assertEqual(r_run.returncode, 0)
        self.assertEqual(r_run.stdout.strip(), "hello-heavy")

        # Verify exclusive locking actually serializes two overlapping commands
        t0 = time.monotonic()
        p1 = subprocess.Popen([str(BIN / "heavy"), "sleep", "0.4"], env=self.env)
        time.sleep(0.1)
        r_busy = subprocess.run([str(BIN / "heavy"), "--status"], env=self.env, capture_output=True, text=True)
        self.assertIn("busy", r_busy.stdout)
        p2 = subprocess.Popen([str(BIN / "heavy"), "sleep", "0.3"], env=self.env, stderr=subprocess.PIPE, text=True)
        p1.wait()
        _, err2 = p2.communicate()
        elapsed = time.monotonic() - t0
        self.assertEqual(p1.returncode, 0)
        self.assertEqual(p2.returncode, 0)
        self.assertGreaterEqual(elapsed, 0.6)
        self.assertIn("queuing", err2)

    def test_waitfor_until_and_hook(self):
        hook_out = self.root / "hook.txt"
        marker = self.root / "done.flag"

        def create_marker():
            time.sleep(0.35)
            marker.write_text("ALL_DONE\n", encoding="utf-8")

        t = threading.Thread(target=create_marker)
        t.start()
        try:
            cmd = [
                sys.executable,
                str(BIN / "waitfor"),
                "unit-test",
                "--until",
                "ALL_DONE",
                "--every",
                "1s",
                "--max",
                "10s",
                "--fg",
                "--hook",
                f'printf "%s|%s" "$AGENTBOX_EVENT" "$AGENTBOX_TITLE" > "{hook_out}"',
                "--",
                "cat",
                str(marker),
            ]
            r = subprocess.run(cmd, env=self.env, capture_output=True, text=True, timeout=15)
            self.assertEqual(r.returncode, 0, msg=r.stderr)
            self.assertTrue(hook_out.exists())
            self.assertIn("until|agentbox: unit-test completed", hook_out.read_text(encoding="utf-8"))
        finally:
            t.join()

    def test_agent_sync_content_diff_preserves_mtime(self):
        primary = self.root / "primary"
        sec = self.root / "secondary"
        skills = self.root / "skills"
        mem = self.root / "memory"
        primary.mkdir()
        skills.mkdir()
        mem.mkdir()
        (primary / "AGENTS.md").write_text("# Core Rules\nAlways test.\n", encoding="utf-8")
        (mem / "MEMORY.md").write_text("- [demo.md](demo.md) — sample note\n", encoding="utf-8")

        cfg = self.root / "config.toml"
        cfg.write_text(
            f"""
[core]
primary_workspace = "{primary}"
skills_dir = "{skills}"
memory_dir = "{mem}"

[agents.claude]
label = "Claude Code"
workspace = "{primary}"

[agents.gemini]
label = "Gemini CLI"
workspace = "{sec}"
""",
            encoding="utf-8",
        )

        r1 = subprocess.run([sys.executable, str(BIN / "agent-sync"), "--config", str(cfg), "--verbose"], capture_output=True, text=True)
        self.assertEqual(r1.returncode, 0, msg=r1.stderr)
        target_agents = sec / "AGENTS.md"
        self.assertTrue(target_agents.exists())
        text = target_agents.read_text(encoding="utf-8")
        self.assertIn("Core Rules", text)
        self.assertIn("sample note", text)
        self.assertTrue((sec / "memory").is_symlink())
        self.assertTrue((sec / ".agents" / "skills").is_symlink())

        mtime1 = target_agents.stat().st_mtime_ns
        time.sleep(0.05)
        r2 = subprocess.run([sys.executable, str(BIN / "agent-sync"), "--config", str(cfg), "--verbose"], capture_output=True, text=True)
        self.assertEqual(r2.returncode, 0)
        self.assertEqual(target_agents.stat().st_mtime_ns, mtime1)

    def test_agent_runner_sync_and_background_handoff(self):
        # 1. Fast synchronous return
        r_fast = subprocess.run(
            [
                sys.executable,
                str(BIN / "agent-runner"),
                "--win",
                "t1",
                "--wait",
                "5",
                "--cmd",
                "echo",
                "fast-reply",
            ],
            env=self.env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(r_fast.returncode, 0, msg=r_fast.stderr)
        self.assertEqual(r_fast.stdout.strip(), "fast-reply")
        self.assertTrue((self.state / "t1.jsonl").exists())

        # 2. Slow turn exceeds foreground wait budget -> background hook fires exactly once
        hook_file = self.root / "bg_hook.txt"
        r_slow = subprocess.run(
            [
                sys.executable,
                str(BIN / "agent-runner"),
                "--win",
                "t2",
                "--wait",
                "0",
                "--hook",
                f'printf "%s" "$AGENTBOX_MESSAGE" >> "{hook_file}"',
                "--cmd",
                "sh -c 'sleep 0.3; echo bg-done'",
                "ignored",
            ],
            env=self.env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(r_slow.returncode, 0, msg=r_slow.stderr)
        self.assertIn("still working in background", r_slow.stdout)

        for _ in range(30):
            if hook_file.exists() and "bg-done" in hook_file.read_text(encoding="utf-8"):
                break
            time.sleep(0.1)
        self.assertTrue(hook_file.exists())
        self.assertEqual(hook_file.read_text(encoding="utf-8").strip(), "bg-done")

    def test_boxcheck_and_boxlive_api(self):
        r = subprocess.run([sys.executable, str(BIN / "boxcheck")], env=self.env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, msg=r.stderr)
        self.assertIn("AgentBox Status", r.stdout)
        self.assertIn("Memory", r.stdout)

        # Smoke test boxlive HTTP API on an ephemeral port
        proc = subprocess.Popen(
            [sys.executable, str(BIN / "boxlive"), "--host", "127.0.0.1", "--port", "18765"],
            env=self.env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        try:
            data = None
            for _ in range(25):
                try:
                    with urllib.request.urlopen("http://127.0.0.1:18765/api/status", timeout=2) as resp:
                        data = json.loads(resp.read().decode("utf-8"))
                    break
                except Exception:
                    time.sleep(0.1)
            self.assertIsNotNone(data)
            self.assertIn("memory", data)
            self.assertIn("heavy", data)
        finally:
            proc.terminate()
            proc.wait(timeout=5)
            if proc.stdout:
                proc.stdout.close()
            if proc.stderr:
                proc.stderr.close()

    def test_privacy_audit_passes_on_repo(self):
        r = subprocess.run([sys.executable, str(REPO / "scripts" / "privacy-audit.py"), str(REPO)], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
