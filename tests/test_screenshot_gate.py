"""Tests for scripts/screenshot_gate.mjs, run as Claude Code runs it: JSON in, JSON out."""

from __future__ import annotations

import json
import os
import shutil
import struct
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "screenshot_gate.mjs"


def png(width: int, height: int) -> bytes:
    return b"\x89PNG\r\n\x1a\n" + struct.pack(">I4sII", 13, b"IHDR", width, height) + b"\x08\x02\0\0\0"


def jpeg(width: int, height: int) -> bytes:
    return b"\xff\xd8\xff\xe0\x00\x04\0\0\xff\xc0" + struct.pack(">HBHH", 11, 8, height, width) + b"\0" * 8


@unittest.skipUnless(shutil.which("node") and shutil.which("git"), "needs node and git")
class ScreenshotGateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.app = Path(self.tmp.name).resolve() / "my app"
        self.app.mkdir()
        self.data = Path(self.tmp.name) / "data"
        self.git("init", "-q", "-b", "main")
        self.write("src/Page.tsx", "one")
        self.write("src/total.ts", "one")
        self.commit("start")

    def git(self, *args: str) -> str:
        identity = ("-c", "user.name=t", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false")
        return subprocess.run(
            ["git", *identity, *args], cwd=self.app, check=True, capture_output=True, text=True
        ).stdout.strip()

    def commit(self, message: str) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def write(self, name: str, content: str | bytes) -> None:
        path = self.app / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())

    def hook(self, event: str, **extra) -> dict:
        payload = {"session_id": "s1", "cwd": str(self.app), "hook_event_name": event, **extra}
        result = subprocess.run(
            ["node", str(SCRIPT)],
            input=json.dumps(payload),
            env={**os.environ, "CLAUDE_PLUGIN_DATA": str(self.data)},
            capture_output=True,
            text=True,
        )
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        return json.loads(result.stdout) if result.stdout else {}

    def start(self) -> None:
        self.assertEqual(self.hook("SessionStart", source="startup"), {})

    def stop(self, **extra) -> dict:
        return self.hook("Stop", **{"stop_hook_active": False, **extra})

    def shoot(self, folder: str = ".design-check", scale: int = 1) -> None:
        self.write(f"{folder}/desktop.png", png(1440 * scale, 1200 * scale))
        self.write(f"{folder}/phone.png", png(390 * scale, 2000 * scale))

    def test_blocks_once_then_lets_claude_finish_with_a_notice(self) -> None:
        self.start()
        self.write("src/Page.tsx", "two")
        first = self.stop()
        self.assertEqual(first["decision"], "block")
        self.assertIn("src/Page.tsx", first["reason"])
        self.assertIn("desktop (1440 x 900) and phone (390 x 844)", first["reason"])
        second = self.stop(stop_hook_active=True)
        self.assertNotIn("decision", second)
        self.assertIn("no new desktop or phone screenshot", second["systemMessage"])
        self.assertEqual(self.stop(), {})

    def test_new_screen_change_after_a_block_is_checked_again(self) -> None:
        self.start()
        self.write("src/Page.tsx", "two")
        self.assertEqual(self.stop()["decision"], "block")
        self.write("src/Page.tsx", "three")
        self.assertEqual(self.stop()["decision"], "block")

    def test_fresh_screenshots_pass(self) -> None:
        for folder, scale in ((".design-check", 1), (".design-check/home", 2), (".playwright-mcp", 1)):
            with self.subTest(folder=folder, scale=scale):
                self.data = Path(self.tmp.name) / f"data-{folder.replace('/', '-')}"
                self.start()
                self.write("src/Page.tsx", f"{folder}{scale}")
                self.shoot(folder, scale)
                self.assertEqual(self.stop(), {})
                shutil.rmtree(self.app / folder)

    def test_jpeg_counts(self) -> None:
        self.start()
        self.write("src/Page.tsx", "two")
        self.write(".design-check/d.jpeg", jpeg(1440, 900))
        self.write(".design-check/p.jpg", jpeg(390, 844))
        self.assertEqual(self.stop(), {})

    def test_only_the_missing_size_is_named(self) -> None:
        self.start()
        self.write("src/Page.tsx", "two")
        self.write(".design-check/d.png", png(1440, 900))
        reason = self.stop()["reason"]
        self.assertIn("no phone (390 x 844) screenshot", reason)
        self.assertNotIn("desktop (", reason)

    def test_old_cropped_or_broken_screenshots_do_not_count(self) -> None:
        self.start()
        self.shoot()
        past = time.time() - 60
        os.utime(self.app / ".design-check/desktop.png", (past, past))
        self.write("src/Page.tsx", "two")
        now = time.time() + 1
        self.write(".design-check/phone.png", png(390, 200))
        self.write(".design-check/broken.png", b"no")
        os.utime(self.app / ".design-check/phone.png", (now, now))
        self.assertIn("desktop (1440 x 900) and phone (390 x 844)", self.stop()["reason"])

    def test_non_screen_work_is_quiet(self) -> None:
        self.start()
        for name in ("src/total.ts", "README.md", "src/Page.test.tsx", "tests/helper.tsx", "src/Card.stories.tsx"):
            self.write(name, "changed")
        self.assertEqual(self.stop(), {})

    def test_changes_from_before_the_session_are_quiet(self) -> None:
        self.write("src/Page.tsx", "already edited")
        self.write("src/New.css", "already there")
        self.start()
        self.assertEqual(self.stop(), {})
        self.commit("commit the earlier work unchanged")
        self.assertEqual(self.stop(), {})

    def test_committed_screen_change_is_caught(self) -> None:
        self.start()
        self.write("src/Page.tsx", "two")
        self.commit("screen")
        self.assertEqual(self.stop()["decision"], "block")

    def test_reverted_change_is_quiet(self) -> None:
        self.start()
        self.write("src/Page.tsx", "two")
        self.commit("screen")
        self.write("src/Page.tsx", "one")
        self.commit("put back")
        self.assertEqual(self.stop(), {})

    def test_commits_from_the_default_branch_are_quiet(self) -> None:
        self.git("checkout", "-q", "-b", "work")
        self.start()
        self.git("checkout", "-q", "main")
        self.write("src/Page.tsx", "someone else")
        self.commit("theirs")
        self.git("update-ref", "refs/remotes/origin/main", "main")
        self.git("checkout", "-q", "work")
        self.git("merge", "-q", "main")
        self.assertEqual(self.stop(), {})

    def test_resume_keeps_the_first_record(self) -> None:
        self.start()
        self.write("src/Page.tsx", "two")
        self.hook("SessionStart", source="resume")
        self.assertEqual(self.stop()["decision"], "block")

    def test_installed_mid_session_starts_from_now(self) -> None:
        self.write("src/Page.tsx", "two")
        self.assertEqual(self.stop(), {})
        self.write("src/Page.tsx", "three")
        self.assertEqual(self.stop()["decision"], "block")

    def test_outside_git_is_quiet(self) -> None:
        plain = Path(self.tmp.name) / "plain"
        plain.mkdir()
        self.assertEqual(self.hook("SessionStart", cwd=str(plain)), {})
        (plain / "page.html").write_text("x")
        self.assertEqual(self.stop(cwd=str(plain)), {})

    def test_repository_without_commits(self) -> None:
        shutil.rmtree(self.app / ".git", onerror=lambda func, path, _: (os.chmod(path, 0o700), func(path)))
        self.git("init", "-q", "-b", "main")
        self.start()
        self.write("src/First.tsx", "new")
        self.commit("first")
        self.assertEqual(self.stop()["decision"], "block")


if __name__ == "__main__":
    unittest.main()
