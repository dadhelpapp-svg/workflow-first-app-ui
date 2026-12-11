#!/usr/bin/env python3
"""Create and verify portable project guidance without replacing local rules."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BRIEF_TEMPLATE = ROOT / "templates" / "PROJECT_BRIEF.md"
MARKER_START = "<!-- workflow-first-app-ui:start -->"
MARKER_END = "<!-- workflow-first-app-ui:end -->"
AGENTS_BLOCK = f"""{MARKER_START}
## Workflow-first development

Use the installed workflow-first-app-ui skill for application-development work (`/workflow-first-app-ui` in Claude Code, `$workflow-first-app-ui` in Codex).

- Read this project's existing architecture, design system, source, and tests before editing.
- Complete `PROJECT_BRIEF.md`, including existing-system research, before greenfield code.
- Record the project's real development, test, build, and browser commands in this file.
- Preserve business rules and authorization boundaries.
- Do not merge or deploy without explicit authorization.

Project-local instructions and the implemented design system remain authoritative.
{MARKER_END}
"""
BRAIN_START = "<!-- project-brain:start -->"
BRAIN_END = "<!-- project-brain:end -->"
BRAIN_BLOCK = f"""{BRAIN_START}
## Project brain

Reuse verified lessons from earlier projects through the local project brain. The helper is `scripts/project_brain.py` in the installed workflow-first-app-ui skill (`~/.claude/skills/workflow-first-app-ui` for Claude Code, `~/.codex/skills/workflow-first-app-ui` for Codex).

- Before building or changing application behavior, run `python ~/.claude/skills/workflow-first-app-ui/scripts/project_brain.py recall "<task>" --project .` and apply only results that fit this project's stack and design system. This project's code and instructions win over a recalled record.
- After the work is verified, propose each genuinely reusable, non-obvious discovery with `project_brain.py candidate <draft.json> --project .` and list the candidates in your report. Skip routine or generic advice, secrets, customer data, and anything not verified in this project.
- Never run `project_brain.py promote` unless the user explicitly approves that candidate. Recall and candidates never authorize publishing, deployment, or external changes.
{BRAIN_END}
"""
CLAUDE_IMPORT = "@AGENTS.md"
CLAUDE_FILE = f"""# Claude Code instructions

Shared agent instructions live in `AGENTS.md` so Claude Code and Codex read the same rules.

{CLAUDE_IMPORT}
"""


def imports_agents(text: str) -> bool:
    return any(line.strip() == CLAUDE_IMPORT for line in text.splitlines())


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Add or verify a project brief, workflow-first and project-brain AGENTS.md blocks, "
            "and a CLAUDE.md import of AGENTS.md."
        )
    )
    parser.add_argument("project", type=Path, help="Existing project directory")
    parser.add_argument(
        "--dry-run", action="store_true", help="Report changes without writing files"
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="Exit nonzero unless the brief, managed AGENTS.md blocks, and CLAUDE.md import are present",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    project = args.project.expanduser().resolve()
    if not project.is_dir():
        raise SystemExit(f"Project directory does not exist: {project}")

    brief = project / "PROJECT_BRIEF.md"
    agents = project / "AGENTS.md"
    claude = project / "CLAUDE.md"

    agents_text = agents.read_text(encoding="utf-8") if agents.exists() else ""
    has_reference = MARKER_START in agents_text and MARKER_END in agents_text
    has_brain = BRAIN_START in agents_text and BRAIN_END in agents_text
    claude_text = claude.read_text(encoding="utf-8") if claude.exists() else ""
    has_import = imports_agents(claude_text)

    if args.check:
        missing: list[str] = []
        if not brief.is_file():
            missing.append("PROJECT_BRIEF.md")
        if not has_reference:
            missing.append("the workflow-first managed block in AGENTS.md")
        if not has_brain:
            missing.append("the project-brain managed block in AGENTS.md")
        if not has_import:
            missing.append("the @AGENTS.md import in CLAUDE.md")
        if missing:
            print("Project bootstrap check failed: " + ", ".join(missing))
            return 1
        print("Project bootstrap check passed.")
        return 0

    changed = False
    if not brief.exists():
        if args.dry_run:
            print(f"Would create project brief: {brief}")
        else:
            shutil.copyfile(BRIEF_TEMPLATE, brief)
            print(f"Created project brief: {brief}")
        changed = True

    blocks = [
        (name, block)
        for present, name, block in (
            (has_reference, "workflow-first", AGENTS_BLOCK),
            (has_brain, "project-brain", BRAIN_BLOCK),
        )
        if not present
    ]
    for name, block in blocks:
        action = "create AGENTS.md with" if not agents.exists() else "append to AGENTS.md"
        if args.dry_run:
            print(f"Would {action} the {name} managed block: {agents}")
        else:
            prefix = agents_text.rstrip()
            agents_text = f"{prefix}\n\n{block}" if prefix else f"# Project instructions\n\n{block}"
            agents.write_text(agents_text, encoding="utf-8", newline="\n")
            print(f"Updated project instructions ({name} block): {agents}")
        changed = True

    if not has_import:
        action = "create CLAUDE.md with" if not claude.exists() else "append to CLAUDE.md"
        if args.dry_run:
            print(f"Would {action} the @AGENTS.md import: {claude}")
        else:
            prefix = claude_text.rstrip()
            updated = f"{prefix}\n\n{CLAUDE_IMPORT}\n" if prefix else CLAUDE_FILE
            claude.write_text(updated, encoding="utf-8", newline="\n")
            print(f"Updated Claude Code instructions: {claude}")
        changed = True

    if not changed:
        print("Project already contains the workflow-first bootstrap files.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
