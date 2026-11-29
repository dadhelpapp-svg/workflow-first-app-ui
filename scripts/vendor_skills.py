#!/usr/bin/env python3
"""Check, update, and install the vendored third-party skills.

The vendored copy lives in vendor/emilkowalski-skills/ and is pinned to the
commit recorded in its upstream.json.

Usage:
  python scripts/vendor_skills.py --check              # is upstream newer than the pinned commit?
  python scripts/vendor_skills.py --update             # re-sync the copy from upstream (review the diff, then commit)
  python scripts/vendor_skills.py --install DIR [DIR]  # copy the skills into one or more skills folders

--check never changes files. It exits 0 when the copy is current, 10 when an
update is available, and 1 when upstream cannot be reached.

--install copies each skill folder into DIR and marks it with a
.workflow-first-vendored file. It replaces only folders that carry that
marker, so a skill you installed another way is left alone and reported.
"""

from __future__ import annotations

import argparse
import datetime
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "vendor" / "emilkowalski-skills"
UPSTREAM = VENDOR / "upstream.json"
MARKER = ".workflow-first-vendored"
UPDATE_AVAILABLE = 10


def load_upstream() -> dict:
    return json.loads(UPSTREAM.read_text(encoding="utf-8"))


def remote_head(repository: str, branch: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", "ls-remote", repository, f"refs/heads/{branch}"],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    line = result.stdout.strip().split("\n", 1)[0]
    return line.split()[0] if line else None


def check() -> int:
    upstream = load_upstream()
    pinned = upstream["commit"]
    head = remote_head(upstream["repository"], upstream["branch"])
    if head is None:
        print(f"Could not reach {upstream['repository']} to check for updates.")
        return 1
    if head == pinned:
        print(f"Vendored skills are current ({pinned[:7]}, synced {upstream['synced']}).")
        return 0
    print(
        f"Update available for vendored skills: pinned {pinned[:7]} "
        f"(synced {upstream['synced']}), upstream {head[:7]}.\n"
        f"Compare: {upstream['repository']}/compare/{pinned}...{head}\n"
        "Run `python scripts/vendor_skills.py --update`, review the diff, then commit."
    )
    return UPDATE_AVAILABLE


def update() -> int:
    upstream = load_upstream()
    with tempfile.TemporaryDirectory() as temp:
        clone = Path(temp) / "upstream"
        subprocess.run(
            ["git", "clone", "--depth", "1", "--branch", upstream["branch"], upstream["repository"], str(clone)],
            check=True,
        )
        head = subprocess.run(
            ["git", "-C", str(clone), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
        if head == upstream["commit"]:
            print(f"Already at {head[:7]}; nothing to update.")
            return 0
        source = clone / "skills"
        if not source.is_dir():
            print("Upstream no longer has a skills/ folder; not updating.", file=sys.stderr)
            return 1
        unexpected = sorted(
            str(path.relative_to(source))
            for path in source.rglob("*")
            if path.is_file() and path.suffix.lower() != ".md"
        )
        shutil.rmtree(VENDOR / "skills")
        shutil.copytree(source, VENDOR / "skills")
        shutil.copy2(clone / "LICENSE", VENDOR / "LICENSE")
    upstream["commit"] = head
    upstream["synced"] = datetime.date.today().isoformat()
    UPSTREAM.write_text(json.dumps(upstream, indent=2) + "\n", encoding="utf-8")
    print(f"Updated vendored skills to {head[:7]}. Review `git diff vendor/` before committing.")
    if unexpected:
        print("Review these non-Markdown files before committing:")
        for name in unexpected:
            print(f"- {name}")
    return 0


def install(destinations: list[str]) -> int:
    skills = sorted(path for path in (VENDOR / "skills").iterdir() if (path / "SKILL.md").is_file())
    commit = load_upstream()["commit"]
    for raw in destinations:
        root = Path(raw).expanduser()
        root.mkdir(parents=True, exist_ok=True)
        installed, skipped = 0, []
        for skill in skills:
            target = root / skill.name
            if target.exists():
                if not (target / MARKER).is_file():
                    skipped.append(skill.name)
                    continue
                shutil.rmtree(target)
            shutil.copytree(skill, target)
            (target / MARKER).write_text(f"emilkowalski/skills@{commit}\n", encoding="utf-8")
            installed += 1
        print(f"Installed {installed} vendored skills into {root}.")
        if skipped:
            print(f"Left {len(skipped)} existing skills that were installed another way: {', '.join(skipped)}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="report whether upstream is newer")
    group.add_argument("--update", action="store_true", help="re-sync the vendored copy from upstream")
    group.add_argument("--install", nargs="+", metavar="DIR", help="copy the skills into skills folders")
    args = parser.parse_args()
    if args.check:
        return check()
    if args.update:
        return update()
    return install(args.install)


if __name__ == "__main__":
    sys.exit(main())
