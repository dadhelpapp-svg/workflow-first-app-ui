"""Tests for scripts/project_brain.py using only the standard library."""

from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("project_brain", ROOT / "scripts" / "project_brain.py")
brain_module = importlib.util.module_from_spec(SPEC)
sys.modules["project_brain"] = brain_module
SPEC.loader.exec_module(brain_module)

DRAFT = {
    "id": "optimistic-inline-row-edit",
    "type": "pattern",
    "title": "Optimistic inline row edits in data tables",
    "summary": "Edit a table cell in place, roll back on a failed save, and keep the row focused.",
    "tasks": ["inline edit table row", "editable data grid"],
    "stack": ["react", "tanstack-query"],
    "capabilities": ["optimistic-update", "data-table"],
    "applicability": "Tables whose rows map one-to-one to a mutable server resource.",
    "guidance": (
        "Snapshot the cached row in onMutate, write the edited value, and restore the snapshot "
        "in onError. Keep focus on the edited cell by its stable row id, not its index."
    ),
    "limitations": ["Not for bulk edits that need a server-side transaction."],
    "provenance": {
        "source_project": "fictional-orders-console",
        "revision": "abc1234",
        "license": "MIT",
        "verification": {
            "method": "unit and Playwright tests",
            "evidence": "rollback.test.tsx and edit-row.spec.ts passed at abc1234",
            "date": "2026-12-10",
        },
    },
}


def run_cli(*args: str) -> tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = brain_module.main(list(args))
    return code, out.getvalue(), err.getvalue()


class BrainTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.brain = Path(self.tmp.name) / "brain"
        self.assertEqual(run_cli("--brain", str(self.brain), "init")[0], 0)

    def cli(self, *args: str) -> tuple[int, str, str]:
        return run_cli("--brain", str(self.brain), *args)

    def write_draft(self, draft: dict, name: str = "draft.json") -> Path:
        path = Path(self.tmp.name) / name
        path.write_text(json.dumps(draft), encoding="utf-8")
        return path

    def add_and_promote(self, draft: dict) -> None:
        code, _, err = self.cli("candidate", str(self.write_draft(draft)))
        self.assertEqual(code, 0, err)
        code, _, err = self.cli("promote", draft["id"], "--approved-by", "Tester")
        self.assertEqual(code, 0, err)


class LifecycleTests(BrainTestCase):
    def test_init_is_idempotent(self) -> None:
        self.assertEqual(self.cli("init")[0], 0)
        for folder in brain_module.SUBDIRS:
            self.assertTrue((self.brain / folder).is_dir())

    def test_candidate_is_not_searchable_until_promoted(self) -> None:
        code, _, err = self.cli("candidate", str(self.write_draft(DRAFT)))
        self.assertEqual(code, 0, err)
        self.assertEqual(brain_module.search(self.brain, "inline edit table"), [])
        stored = json.loads((self.brain / "candidates" / f"{DRAFT['id']}.json").read_text())
        self.assertEqual(stored["status"], "candidate")
        self.assertNotIn("approval", stored)

        code, _, _ = self.cli("promote", DRAFT["id"], "--approved-by", "Tester")
        self.assertEqual(code, 0)
        self.assertFalse((self.brain / "candidates" / f"{DRAFT['id']}.json").exists())
        record = json.loads((self.brain / "records" / f"{DRAFT['id']}.json").read_text())
        self.assertEqual(record["status"], "trusted")
        self.assertEqual(record["approval"]["approved_by"], "Tester")
        self.assertEqual(self.cli("validate")[0], 0)

    def test_promote_requires_a_named_approver(self) -> None:
        self.cli("candidate", str(self.write_draft(DRAFT)))
        code, _, err = self.cli("promote", DRAFT["id"], "--approved-by", "  ")
        self.assertEqual(code, 1)
        self.assertIn("approved", err)
        with self.assertRaises(SystemExit):
            with contextlib.redirect_stderr(io.StringIO()):
                self.cli("promote", DRAFT["id"])

    def test_candidate_cannot_smuggle_approval_or_trusted_status(self) -> None:
        draft = dict(DRAFT, status="trusted", approval={"approved_by": "Agent", "date": "2026-12-10"})
        self.assertEqual(self.cli("candidate", str(self.write_draft(draft)))[0], 0)
        stored = json.loads((self.brain / "candidates" / f"{DRAFT['id']}.json").read_text())
        self.assertEqual(stored["status"], "candidate")
        self.assertNotIn("approval", stored)

    def test_rejected_candidate_is_not_proposed_again(self) -> None:
        self.cli("candidate", str(self.write_draft(DRAFT)))
        self.assertEqual(self.cli("reject", DRAFT["id"], "--reason", "too narrow")[0], 0)
        code, _, err = self.cli("candidate", str(self.write_draft(DRAFT)))
        self.assertEqual(code, 1)
        self.assertIn("rejected/", err)

    def test_candidate_fills_provenance_from_git(self) -> None:
        project = Path(self.tmp.name) / "sample-app"
        project.mkdir()
        git = ["git", "-C", str(project), "-c", "user.name=T", "-c", "user.email=t@example.invalid"]
        subprocess.run([*git, "init", "-q"], check=True)
        (project / "README.md").write_text("sample\n")
        subprocess.run([*git, "add", "."], check=True)
        subprocess.run([*git, "commit", "-qm", "init"], check=True)
        draft = copy.deepcopy(DRAFT)
        del draft["provenance"]["source_project"], draft["provenance"]["revision"]
        code, _, err = self.cli("candidate", str(self.write_draft(draft)), "--project", str(project))
        self.assertEqual(code, 0, err)
        stored = json.loads((self.brain / "candidates" / f"{DRAFT['id']}.json").read_text())
        self.assertEqual(stored["provenance"]["source_project"], "sample-app")
        self.assertRegex(stored["provenance"]["revision"], r"^[0-9a-f]{7,}$")

    def test_asset_is_copied_and_referenced(self) -> None:
        asset = Path(self.tmp.name) / "useOptimisticRow.ts"
        asset.write_text("export function useOptimisticRow() {}\n")
        code, _, err = self.cli("candidate", str(self.write_draft(DRAFT)), "--asset", str(asset))
        self.assertEqual(code, 0, err)
        self.assertTrue((self.brain / "assets" / DRAFT["id"] / asset.name).is_file())
        self.assertEqual(self.cli("validate")[0], 0)


class ValidationTests(BrainTestCase):
    def errors_for(self, draft: dict, status: str = "candidate") -> list[str]:
        entry = dict(copy.deepcopy(draft), schema=1, status=status, created="2026-12-10")
        return brain_module.validate_entry(entry, self.brain, status)

    def test_valid_draft_passes(self) -> None:
        self.assertEqual(self.errors_for(DRAFT), [])

    def test_missing_provenance_is_reported(self) -> None:
        draft = copy.deepcopy(DRAFT)
        del draft["provenance"]["license"]
        del draft["provenance"]["verification"]["evidence"]
        errors = self.errors_for(draft)
        self.assertIn("missing provenance.license", errors)
        self.assertIn("missing provenance.verification.evidence", errors)

    def test_malformed_fields_are_reported(self) -> None:
        draft = dict(DRAFT, id="Bad Id", type="essay", stack=[], colour="red")
        errors = " | ".join(self.errors_for(draft))
        for expected in ("kebab-case", "type must be", "stack must be", "unknown fields: colour"):
            self.assertIn(expected, errors)

    def test_malformed_json_file_is_reported(self) -> None:
        (self.brain / "records" / "broken.json").write_text("{not json")
        errors = brain_module.validate_brain(self.brain)
        self.assertTrue(any("malformed JSON" in e for e in errors))

    def test_trusted_record_without_approval_fails(self) -> None:
        self.assertIn("trusted records need approval.approved_by", self.errors_for(DRAFT, "trusted"))

    def test_secret_like_content_is_reported(self) -> None:
        fake_key = "sk-" + "a1B2c3D4e5F6g7H8i9J0kLmN"
        draft = dict(DRAFT, guidance=DRAFT["guidance"] + f" Example key {fake_key}.")
        self.assertTrue(any("API key" in e for e in self.errors_for(draft)))
        assignment = "pass" + "word = 'hunter2hunter2'"
        draft = dict(DRAFT, guidance=DRAFT["guidance"] + " " + assignment)
        self.assertTrue(any("credential assignment" in e for e in self.errors_for(draft)))

    def test_generic_advice_is_reported(self) -> None:
        draft = dict(DRAFT, guidance="Always follow best practices and test thoroughly. " * 3)
        self.assertTrue(any("generic advice" in e for e in self.errors_for(draft)))

    def test_library_component_theme_and_animation_rules(self) -> None:
        errors = " | ".join(self.errors_for(dict(DRAFT, type="theme")))
        self.assertIn("theme records need a stored asset", errors)
        errors = " | ".join(self.errors_for(dict(DRAFT, type="component-library")))
        self.assertIn("component-library records need source", errors)
        errors = " | ".join(self.errors_for(dict(DRAFT, type="component")))
        self.assertIn("need a stored asset", errors)
        errors = " | ".join(self.errors_for(dict(DRAFT, type="animation")))
        self.assertIn("animation records need motion", errors)
        motion = {"technique": "library", "reduced_motion": "skip", "duration_ms": -5, "spin": True}
        errors = " | ".join(self.errors_for(dict(DRAFT, type="animation", motion=motion)))
        for expected in ("reduced_motion must say", "duration_ms must be", "unknown motion fields", "need source"):
            self.assertIn(expected, errors)
        source = {"name": "X", "url": "http://x.dev", "version": "1", "access": "stolen"}
        errors = " | ".join(self.errors_for(dict(DRAFT, type="component-library", source=source)))
        self.assertIn("source.url must use https", errors)
        self.assertIn("source.access must be one of", errors)

    def test_equation_examples_are_checked(self) -> None:
        formula = {
            "expression": "round(subtotal_cents * rate_bps / 10000)",
            "variables": {"subtotal_cents": "order subtotal in cents", "rate_bps": "tax rate in basis points"},
            "test_cases": [{"inputs": {"subtotal_cents": 1999, "rate_bps": 825}, "expected": 165}],
        }
        self.assertEqual(self.errors_for(dict(DRAFT, type="equation", formula=formula)), [])
        wrong = copy.deepcopy(formula)
        wrong["test_cases"][0]["expected"] = 170
        self.assertIn("formula test case 1 gives 165, expected 170", self.errors_for(dict(DRAFT, type="equation", formula=wrong)))
        unsafe = dict(formula, expression="__import__('os').system('true')")
        errors = " | ".join(self.errors_for(dict(DRAFT, type="equation", formula=unsafe)))
        self.assertIn("cannot be evaluated", errors)
        missing = dict(formula, test_cases=[{"inputs": {"subtotal_cents": 1}, "expected": 0}])
        self.assertIn("missing inputs: rate_bps", " | ".join(self.errors_for(dict(DRAFT, type="equation", formula=missing))))
        self.assertIn("equation records need formula", " | ".join(self.errors_for(dict(DRAFT, type="equation"))))
        self.assertIn("need a stored asset", " | ".join(self.errors_for(dict(DRAFT, type="functionality"))))

    def test_vague_evidence_is_reported(self) -> None:
        draft = copy.deepcopy(DRAFT)
        draft["provenance"]["verification"]["evidence"] = "it works"
        self.assertTrue(any("too vague" in e for e in self.errors_for(draft)))

    def test_broken_references_are_reported(self) -> None:
        draft = dict(DRAFT, references=[{"path": "assets/missing.ts"}, {"path": "../outside.txt"}, {"url": "http://x"}])
        errors = " | ".join(self.errors_for(draft))
        self.assertIn("broken reference: assets/missing.ts", errors)
        self.assertIn("must stay inside the brain", errors)
        self.assertIn("must use https", errors)
        self.add_and_promote(DRAFT)
        record = self.brain / "records" / f"{DRAFT['id']}.json"
        data = json.loads(record.read_text())
        data["related"] = ["does-not-exist"]
        record.write_text(json.dumps(data))
        self.assertTrue(any("related id does not exist" in e for e in brain_module.validate_brain(self.brain)))

    def test_duplicates_are_reported(self) -> None:
        self.add_and_promote(DRAFT)
        same_title = dict(DRAFT, id="another-id")
        code, _, err = self.cli("candidate", str(self.write_draft(same_title)))
        self.assertEqual(code, 1)
        self.assertIn("duplicate title", err)
        near = dict(DRAFT, id="third-id", title="Optimistic inline row edits for data tables")
        code, _, err = self.cli("candidate", str(self.write_draft(near)))
        self.assertEqual(code, 1)
        self.assertIn("near-duplicate", err)
        code, _, err = self.cli("candidate", str(self.write_draft(DRAFT)))
        self.assertIn("duplicate id", err)


class SearchTests(BrainTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.add_and_promote(DRAFT)
        vue = copy.deepcopy(DRAFT)
        vue.update(
            id="vue-form-autosave",
            title="Debounced autosave for long forms",
            summary="Autosave a draft form after typing stops and show a saved indicator.",
            tasks=["autosave form", "draft form"],
            stack=["vue"],
            capabilities=["autosave"],
            type="workflow",
        )
        self.add_and_promote(vue)
        generic = copy.deepcopy(DRAFT)
        generic.update(
            id="empty-state-copy",
            title="Empty states that point to the next action",
            summary="Give an empty table one primary action that creates the first item.",
            tasks=["empty table state"],
            stack=["any"],
            capabilities=["empty-state", "data-table"],
            type="component",
            source={"name": "shadcn/ui", "url": "https://ui.shadcn.com/docs/components/empty", "version": "3.5.0", "access": "free"},
        )
        self.add_and_promote(generic)

    def ids(self, results) -> list[str]:
        return [entry["id"] for _, entry in results]

    def test_task_text_ranks_relevant_record_first(self) -> None:
        results = brain_module.search(self.brain, "Let users edit an order row inline in the table")
        self.assertEqual(self.ids(results)[0], DRAFT["id"])

    def test_stack_filter_excludes_other_stacks_but_keeps_any(self) -> None:
        results = brain_module.search(self.brain, "", stack=["react"], limit=10)
        self.assertEqual(sorted(self.ids(results)), ["empty-state-copy", DRAFT["id"]])

    def test_capability_and_type_filters(self) -> None:
        self.assertEqual(self.ids(brain_module.search(self.brain, capabilities=["autosave"])), ["vue-form-autosave"])
        self.assertEqual(self.ids(brain_module.search(self.brain, types=["component"])), ["empty-state-copy"])

    def test_library_and_animation_records_are_searchable_and_grabbable(self) -> None:
        library = copy.deepcopy(DRAFT)
        library.update(
            id="reui-data-grid",
            type="component-library",
            title="ReUI data grid for dense admin tables",
            summary="A free ReUI registry data grid with column pinning and resizing that inherits the shadcn theme.",
            tasks=["dense admin table", "column pinning"],
            stack=["react", "shadcn"],
            capabilities=["data-grid"],
            source={
                "name": "ReUI",
                "url": "https://reui.io/docs/data-grid",
                "version": "registry 2026-12-01",
                "access": "mixed",
                "install": "npx shadcn@latest add @reui/data-grid",
            },
        )
        self.add_and_promote(library)
        asset = Path(self.tmp.name) / "pill.css"
        asset.write_text(".pill { transition: translate 200ms ease-out; }\n")
        animation = copy.deepcopy(DRAFT)
        animation.update(
            id="shared-tab-pill",
            type="animation",
            title="Shared sliding pill for active tabs",
            summary="One absolutely positioned pill slides between tabs with a CSS transition on translate and width.",
            tasks=["active tab indicator", "segmented control"],
            stack=["any"],
            capabilities=["tab-indicator"],
            motion={"technique": "css", "style": "subtle", "duration_ms": 200, "reduced_motion": "The pill jumps to the active tab with no transition."},
        )
        code, _, err = self.cli("candidate", str(self.write_draft(animation)), "--asset", str(asset))
        self.assertEqual(code, 0, err)
        self.cli("promote", "shared-tab-pill", "--approved-by", "Tester")

        results = brain_module.search(self.brain, "pin columns in an admin table", types=["component-library"])
        self.assertEqual(self.ids(results), ["reui-data-grid"])
        code, out, _ = self.cli("recall", "animate", "the", "active", "tab", "indicator", "--stack", "react")
        self.assertIn("Motion: css, style subtle, duration_ms 200; reduced motion:", out)
        code, out, _ = self.cli("assets", "shared-tab-pill")
        self.assertTrue(out.strip().endswith("assets/shared-tab-pill/pill.css"))
        code, out, _ = self.cli("assets", "reui-data-grid")
        self.assertIn("install: npx shadcn@latest add @reui/data-grid", out)

    def test_theme_records_are_found_by_capability_and_grabbable(self) -> None:
        stylesheet = Path(self.tmp.name) / "theme.css"
        stylesheet.write_text(":root { --background: #f8f4ed; --primary: #c3a15f; }\n")
        theme = copy.deepcopy(DRAFT)
        theme.update(
            id="warm-house-theme",
            type="theme",
            title="Warm house theme with ivory surfaces and gold primary",
            summary="Design tokens, fonts, and base component classes that new apps start from instead of blank CSS.",
            tasks=["start a new app look", "house theme"],
            stack=["any"],
            capabilities=["house-theme", "design-tokens"],
        )
        code, _, err = self.cli("candidate", str(self.write_draft(theme)), "--asset", str(stylesheet))
        self.assertEqual(code, 0, err)
        self.cli("promote", "warm-house-theme", "--approved-by", "Tester")
        results = brain_module.search(self.brain, "house theme", types=["theme"], capabilities=["house-theme"])
        self.assertEqual(self.ids(results), ["warm-house-theme"])
        code, out, _ = self.cli("assets", "warm-house-theme")
        self.assertTrue(out.strip().endswith("assets/warm-house-theme/theme.css"))

    def test_unrelated_task_returns_nothing(self) -> None:
        self.assertEqual(brain_module.search(self.brain, "configure kubernetes ingress"), [])

    def test_recall_detects_project_stack(self) -> None:
        project = Path(self.tmp.name) / "react-app"
        project.mkdir()
        (project / "package.json").write_text(json.dumps({"dependencies": {"react": "19", "@tanstack/react-query": "5"}}))
        (project / "components.json").write_text("{}")
        self.assertEqual(brain_module.detect_stack(project), ["react", "shadcn", "tanstack-query"])
        code, out, _ = self.cli("recall", "autosave the order form", "--project", str(project))
        self.assertEqual(code, 0)
        self.assertNotIn("vue-form-autosave", out)
        code, out, _ = self.cli("recall", "inline edit table row", "--project", str(project))
        self.assertIn("## Optimistic inline row edits in data tables", out)
        self.assertIn("Provenance: fictional-orders-console @ abc1234", out)

    def test_recall_without_brain_is_not_an_error(self) -> None:
        code, out, _ = run_cli("--brain", str(Path(self.tmp.name) / "none"), "recall", "anything")
        self.assertEqual(code, 0)
        self.assertIn("No project brain", out)


if __name__ == "__main__":
    unittest.main()
