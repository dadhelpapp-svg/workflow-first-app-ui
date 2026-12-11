"""Tests for scripts/bootstrap_project.py."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "bootstrap_project.py"


def bootstrap(project: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), str(project), *args], capture_output=True, text=True)


class BootstrapTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name)

    def read(self, name: str) -> str:
        return (self.project / name).read_text(encoding="utf-8")

    def test_new_project_gets_both_blocks_and_import(self) -> None:
        self.assertEqual(bootstrap(self.project, "--check").returncode, 1)
        self.assertEqual(bootstrap(self.project).returncode, 0)
        agents = self.read("AGENTS.md")
        self.assertIn("<!-- workflow-first-app-ui:start -->", agents)
        self.assertIn("<!-- project-brain:start -->", agents)
        self.assertIn("project_brain.py recall", agents)
        self.assertIn("promote", agents)
        self.assertIn("@AGENTS.md", self.read("CLAUDE.md").splitlines())
        self.assertNotIn("project_brain.py", self.read("CLAUDE.md"))
        self.assertEqual(bootstrap(self.project, "--check").returncode, 0)

    def test_rerun_is_idempotent(self) -> None:
        bootstrap(self.project)
        before = {name: self.read(name) for name in ("AGENTS.md", "CLAUDE.md", "PROJECT_BRIEF.md")}
        result = bootstrap(self.project)
        self.assertIn("already contains", result.stdout)
        self.assertEqual(before, {name: self.read(name) for name in before})

    def test_existing_instructions_are_preserved_and_brain_block_added(self) -> None:
        (self.project / "AGENTS.md").write_text(
            "# Local rules\n\nUse pnpm.\n\n<!-- workflow-first-app-ui:start -->\nold\n<!-- workflow-first-app-ui:end -->\n"
        )
        (self.project / "CLAUDE.md").write_text("# Claude\n\n@AGENTS.md\n")
        result = bootstrap(self.project, "--check")
        self.assertIn("project-brain managed block", result.stdout)
        bootstrap(self.project)
        agents = self.read("AGENTS.md")
        self.assertTrue(agents.startswith("# Local rules\n\nUse pnpm."))
        self.assertEqual(agents.count("<!-- workflow-first-app-ui:start -->"), 1)
        self.assertEqual(agents.count("<!-- project-brain:start -->"), 1)
        self.assertEqual(self.read("CLAUDE.md"), "# Claude\n\n@AGENTS.md\n")

    def test_dry_run_writes_nothing(self) -> None:
        result = bootstrap(self.project, "--dry-run")
        self.assertIn("project-brain managed block", result.stdout)
        self.assertEqual(list(self.project.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
