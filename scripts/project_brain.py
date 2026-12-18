#!/usr/bin/env python3
"""Local, file-based project brain: recall verified lessons and queue new candidates.

Trusted records live in ``records/``, proposed lessons wait in ``candidates/`` until
someone explicitly approves them, and rejected proposals move to ``rejected/``.
Every entry is one JSON file named after its id. Only the standard library is used.
"""

from __future__ import annotations

import argparse
import ast
import math
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterable

SCHEMA_VERSION = 1
DEFAULT_HOME = Path("~/.project-brain")
SUBDIRS = ("records", "candidates", "rejected", "assets")
TYPES = (
    "pattern",
    "component",
    "component-library",
    "animation",
    "theme",
    "equation",
    "functionality",
    "asset",
    "pitfall",
    "workflow",
)
ACCESS = ("free", "paid", "mixed", "user-licensed")
TECHNIQUES = ("css", "waapi", "svg", "canvas", "library")
STATUSES = {"records": "trusted", "candidates": "candidate"}

ID_PATTERN = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
REQUIRED_TEXT = ("id", "type", "title", "summary", "guidance", "applicability", "status", "created")
REQUIRED_LISTS = ("tasks", "stack", "capabilities", "limitations")
ALLOWED_KEYS = set(REQUIRED_TEXT) | set(REQUIRED_LISTS) | {
    "schema",
    "provenance",
    "references",
    "related",
    "source",
    "motion",
    "formula",
    "approval",
}
LIMITS = {"id": 64, "title": 100, "summary": 300, "applicability": 500, "guidance": 4000}
MIN_GUIDANCE = 80
MIN_EVIDENCE = 20
NEAR_DUPLICATE = 0.8

SECRET_PATTERNS = {
    "private key": re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"),
    "GitHub token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b"),
    "API key (sk-)": re.compile(r"\bsk-(?:ant-)?[A-Za-z0-9_-]{20,}\b"),
    "AWS access key": re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
    "Google API key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    "Slack token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"),
    "JSON Web Token": re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    "credential assignment": re.compile(
        r"(?i)\b(?:api[_-]?key|secret|password|passwd|access[_-]?token|auth[_-]?token)\b[\"']?\s*[:=]\s*[\"'][^\"'\s]{8,}[\"']"
    ),
    "credentials in URL": re.compile(r"\b[a-z][a-z0-9+.-]*://[^/\s:@]+:[^/\s:@]+@"),
}

# Advice any model could produce without having done the work. Records must carry
# project-specific, verified knowledge instead.
GENERIC_PHRASES = (
    "follow best practices",
    "write clean code",
    "keep code clean",
    "test thoroughly",
    "make sure to test",
    "use meaningful names",
    "ensure good ux",
    "it is important to",
    "always remember to",
)

STOPWORDS = set(
    "a an and are as at be by for from in into is it of on or that the this to with "
    "add build create make new use using app application page feature want need".split()
)

STACK_MARKERS = {
    "react": "react",
    "react-dom": "react",
    "next": "nextjs",
    "vue": "vue",
    "nuxt": "nuxt",
    "svelte": "svelte",
    "@sveltejs/kit": "sveltekit",
    "@angular/core": "angular",
    "astro": "astro",
    "solid-js": "solid",
    "vite": "vite",
    "typescript": "typescript",
    "tailwindcss": "tailwind",
    "@tanstack/react-query": "tanstack-query",
    "@tanstack/react-table": "tanstack-table",
    "express": "express",
    "hono": "hono",
    "prisma": "prisma",
    "@prisma/client": "prisma",
    "drizzle-orm": "drizzle",
    "@supabase/supabase-js": "supabase",
    "@playwright/test": "playwright",
    "vitest": "vitest",
    "jest": "jest",
    "zod": "zod",
    "django": "django",
    "fastapi": "fastapi",
    "flask": "flask",
    "sqlalchemy": "sqlalchemy",
    "pytest": "pytest",
}


# ---------------------------------------------------------------- storage


def brain_home(explicit: str | None) -> Path:
    raw = explicit or os.environ.get("PROJECT_BRAIN_HOME") or str(DEFAULT_HOME)
    return Path(raw).expanduser().resolve()


def load_entries(brain: Path, folder: str) -> list[tuple[Path, Any]]:
    directory = brain / folder
    if not directory.is_dir():
        return []
    entries = []
    for path in sorted(directory.glob("*.json")):
        try:
            entries.append((path, json.loads(path.read_text(encoding="utf-8"))))
        except (json.JSONDecodeError, UnicodeDecodeError) as error:
            entries.append((path, error))
    return entries


def write_entry(path: Path, entry: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entry, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def today() -> str:
    return dt.date.today().isoformat()


# ---------------------------------------------------------------- validation


def tokens(text: str) -> set[str]:
    words = set()
    for word in re.findall(r"[a-z0-9]+", text.lower()):
        if word in STOPWORDS:
            continue
        if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
            word = word[:-1]
        words.add(word)
    return words


def similarity(first: set[str], second: set[str]) -> float:
    if not first or not second:
        return 0.0
    return len(first & second) / len(first | second)


def find_secrets(text: str) -> list[str]:
    return [label for label, pattern in SECRET_PATTERNS.items() if pattern.search(text)]


def check_text(entry: dict[str, Any], key: str, errors: list[str]) -> str:
    value = entry.get(key)
    if not isinstance(value, str) or not value.strip():
        errors.append(f"missing or empty field: {key}")
        return ""
    if key in LIMITS and len(value) > LIMITS[key]:
        errors.append(f"{key} is longer than {LIMITS[key]} characters")
    return value


def validate_entry(entry: Any, brain: Path, expected_status: str, filename: str | None = None) -> list[str]:
    """Return structural, provenance, reference, and content errors for one entry."""
    if not isinstance(entry, dict):
        return ["entry must be a JSON object"]
    errors: list[str] = []
    unknown = sorted(set(entry) - ALLOWED_KEYS)
    if unknown:
        errors.append(f"unknown fields: {', '.join(unknown)}")
    if entry.get("schema") != SCHEMA_VERSION:
        errors.append(f"schema must be {SCHEMA_VERSION}")

    values = {key: check_text(entry, key, errors) for key in REQUIRED_TEXT}
    entry_id = values["id"]
    if entry_id and not ID_PATTERN.match(entry_id):
        errors.append("id must be lowercase kebab-case")
    if filename and entry_id and filename != f"{entry_id}.json":
        errors.append(f"file name must be {entry_id}.json")
    if values["type"] and values["type"] not in TYPES:
        errors.append(f"type must be one of: {', '.join(TYPES)}")
    if values["status"] and values["status"] != expected_status:
        errors.append(f"status must be {expected_status!r} in this folder")
    if values["created"] and not DATE_PATTERN.match(values["created"]):
        errors.append("created must be YYYY-MM-DD")
    if values["guidance"] and len(values["guidance"].strip()) < MIN_GUIDANCE:
        errors.append(f"guidance is shorter than {MIN_GUIDANCE} characters; record the concrete, verified detail")

    for key in REQUIRED_LISTS:
        items = entry.get(key)
        if not isinstance(items, list) or not items or not all(isinstance(i, str) and i.strip() for i in items):
            errors.append(f"{key} must be a non-empty list of strings")

    provenance = entry.get("provenance")
    if not isinstance(provenance, dict):
        errors.append("missing provenance")
    else:
        for key in ("source_project", "revision", "license"):
            if not isinstance(provenance.get(key), str) or not provenance[key].strip():
                errors.append(f"missing provenance.{key}")
        verification = provenance.get("verification")
        if not isinstance(verification, dict):
            errors.append("missing provenance.verification")
        else:
            for key in ("method", "evidence", "date"):
                if not isinstance(verification.get(key), str) or not verification[key].strip():
                    errors.append(f"missing provenance.verification.{key}")
            evidence = verification.get("evidence")
            if isinstance(evidence, str) and 0 < len(evidence.strip()) < MIN_EVIDENCE:
                errors.append("provenance.verification.evidence is too vague; name the check and its result")
            date = verification.get("date")
            if isinstance(date, str) and date and not DATE_PATTERN.match(date):
                errors.append("provenance.verification.date must be YYYY-MM-DD")
        extra = sorted(set(provenance) - {"source_project", "revision", "license", "verification"})
        if extra:
            errors.append(f"unknown provenance fields: {', '.join(extra)}")

    errors.extend(validate_source_and_motion(entry, values["type"]))

    approval = entry.get("approval")
    if expected_status == "trusted":
        if not isinstance(approval, dict) or not str(approval.get("approved_by", "")).strip():
            errors.append("trusted records need approval.approved_by")
        elif not DATE_PATTERN.match(str(approval.get("date", ""))):
            errors.append("approval.date must be YYYY-MM-DD")
    elif approval is not None:
        errors.append("candidates must not carry approval; use promote")

    references = entry.get("references", [])
    for reference in references if isinstance(references, list) else []:
        if not isinstance(reference, dict) or len(reference) != 1 or not ({"path", "url"} & set(reference)):
            errors.append("each reference must be {\"path\": ...} or {\"url\": ...}")
            continue
        if "url" in reference:
            if not str(reference["url"]).startswith("https://"):
                errors.append(f"reference URL must use https: {reference['url']}")
            continue
        relative = str(reference["path"])
        target = (brain / relative).resolve()
        if Path(relative).is_absolute() or brain.resolve() not in target.parents:
            errors.append(f"reference path must stay inside the brain: {relative}")
        elif not target.is_file():
            errors.append(f"broken reference: {relative}")
        else:
            labels = find_secrets(target.read_text(encoding="utf-8", errors="ignore"))
            errors.extend(f"possible {label} in referenced file {relative}" for label in labels)
    if "references" in entry and not isinstance(entry["references"], list):
        errors.append("references must be a list")
    if "related" in entry and not (
        isinstance(entry["related"], list) and all(isinstance(i, str) for i in entry["related"])
    ):
        errors.append("related must be a list of record ids")

    serialized = json.dumps(entry, ensure_ascii=False)
    errors.extend(f"possible {label} in entry" for label in find_secrets(serialized))
    lowered = f"{values['summary']} {values['guidance']}".lower()
    generic = [phrase for phrase in GENERIC_PHRASES if phrase in lowered]
    if generic:
        errors.append(f"generic advice ({', '.join(generic)}); record project-specific, verified detail instead")
    return errors


def validate_source_and_motion(entry: dict[str, Any], entry_type: str) -> list[str]:
    """Libraries, components, and animations must point at something concrete to reuse."""
    errors: list[str] = []
    source = entry.get("source")
    if source is not None:
        if not isinstance(source, dict):
            return ["source must be an object"]
        for key in ("name", "url", "version", "access"):
            if not isinstance(source.get(key), str) or not source[key].strip():
                errors.append(f"missing source.{key}")
        if isinstance(source.get("url"), str) and source["url"] and not source["url"].startswith("https://"):
            errors.append("source.url must use https")
        if source.get("access") and source.get("access") not in ACCESS:
            errors.append(f"source.access must be one of: {', '.join(ACCESS)}")
        extra = sorted(set(source) - {"name", "url", "version", "access", "install"})
        if extra:
            errors.append(f"unknown source fields: {', '.join(extra)}")

    motion = entry.get("motion")
    if motion is not None:
        if not isinstance(motion, dict):
            return errors + ["motion must be an object"]
        if motion.get("technique") not in TECHNIQUES:
            errors.append(f"motion.technique must be one of: {', '.join(TECHNIQUES)}")
        reduced = motion.get("reduced_motion")
        if not isinstance(reduced, str) or len(reduced.strip()) < 15:
            errors.append("motion.reduced_motion must say what happens under prefers-reduced-motion")
        duration = motion.get("duration_ms")
        if duration is not None and (not isinstance(duration, int) or isinstance(duration, bool) or duration <= 0):
            errors.append("motion.duration_ms must be a positive integer")
        extra = sorted(set(motion) - {"technique", "style", "duration_ms", "easing", "reduced_motion"})
        if extra:
            errors.append(f"unknown motion fields: {', '.join(extra)}")

    formula = entry.get("formula")
    if formula is not None:
        errors.extend(validate_formula(formula))
    elif entry_type == "equation":
        errors.append("equation records need formula (expression, variables, test_cases)")

    references = entry.get("references") if isinstance(entry.get("references"), list) else []
    has_asset = any(isinstance(r, dict) and "path" in r for r in references)
    if entry_type == "component-library" and source is None:
        errors.append("component-library records need source (name, url, version, access)")
    if entry_type == "animation":
        if motion is None:
            errors.append("animation records need motion (technique, reduced_motion)")
        elif motion.get("technique") == "library" and source is None:
            errors.append("library-based animations need source (name, url, version, access)")
    if entry_type in ("component", "animation", "theme", "functionality") and not has_asset and source is None:
        errors.append(f"{entry_type} records need a stored asset (references path) or a source to fetch it from")
    return errors


SAFE_FUNCTIONS = {
    "abs": abs, "min": min, "max": max, "round": round,
    "sqrt": math.sqrt, "exp": math.exp, "log": math.log, "log10": math.log10,
    "sin": math.sin, "cos": math.cos, "tan": math.tan, "atan2": math.atan2,
    "floor": math.floor, "ceil": math.ceil, "hypot": math.hypot,
}
SAFE_CONSTANTS = {"pi": math.pi, "e": math.e}
SAFE_OPERATORS = {
    ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b,
    ast.Div: lambda a, b: a / b, ast.FloorDiv: lambda a, b: a // b, ast.Mod: lambda a, b: a % b,
    ast.Pow: lambda a, b: a ** b, ast.USub: lambda a: -a, ast.UAdd: lambda a: +a,
}


def evaluate(expression: str, inputs: dict[str, float]) -> float:
    """Evaluate a plain arithmetic expression; anything else raises ValueError."""

    def visit(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            return node.value
        if isinstance(node, ast.Name):
            if node.id in inputs:
                return inputs[node.id]
            if node.id in SAFE_CONSTANTS:
                return SAFE_CONSTANTS[node.id]
            raise ValueError(f"unknown name {node.id!r}")
        if isinstance(node, ast.BinOp) and type(node.op) in SAFE_OPERATORS:
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Pow) and abs(right) > 100:
                raise ValueError("exponent is too large")
            return SAFE_OPERATORS[type(node.op)](left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in SAFE_OPERATORS:
            return SAFE_OPERATORS[type(node.op)](visit(node.operand))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in SAFE_FUNCTIONS:
            if node.keywords:
                raise ValueError("keyword arguments are not allowed")
            return SAFE_FUNCTIONS[node.func.id](*[visit(arg) for arg in node.args])
        raise ValueError(f"unsupported syntax: {type(node).__name__}")

    if len(expression) > 500:
        raise ValueError("expression is longer than 500 characters")
    return visit(ast.parse(expression, mode="eval"))


def validate_formula(formula: Any) -> list[str]:
    """Equations must be executable arithmetic with worked examples that actually hold."""
    if not isinstance(formula, dict):
        return ["formula must be an object"]
    errors: list[str] = []
    extra = sorted(set(formula) - {"expression", "variables", "test_cases", "notation", "tolerance"})
    if extra:
        errors.append(f"unknown formula fields: {', '.join(extra)}")
    expression = formula.get("expression")
    variables = formula.get("variables")
    cases = formula.get("test_cases")
    if not isinstance(expression, str) or not expression.strip():
        errors.append("missing formula.expression")
    if not isinstance(variables, dict) or not variables or not all(
        isinstance(k, str) and isinstance(v, str) and v.strip() for k, v in variables.items()
    ):
        errors.append("formula.variables must map each input name to its meaning and unit")
        variables = {}
    if not isinstance(cases, list) or not cases:
        errors.append("formula.test_cases needs at least one worked example")
        cases = []
    tolerance = formula.get("tolerance", 1e-9)
    if not isinstance(tolerance, (int, float)) or isinstance(tolerance, bool) or tolerance < 0:
        errors.append("formula.tolerance must be a non-negative number")
        tolerance = 1e-9
    if errors:
        return errors
    for index, case in enumerate(cases, 1):
        inputs = case.get("inputs") if isinstance(case, dict) else None
        expected = case.get("expected") if isinstance(case, dict) else None
        if not isinstance(inputs, dict) or not isinstance(expected, (int, float)) or isinstance(expected, bool):
            errors.append(f"formula test case {index} needs inputs and a numeric expected value")
            continue
        missing = sorted(set(variables) - set(inputs))
        if missing:
            errors.append(f"formula test case {index} is missing inputs: {', '.join(missing)}")
            continue
        numeric = {k: v for k, v in inputs.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
        try:
            actual = evaluate(expression, numeric)
        except (ValueError, SyntaxError, ArithmeticError, TypeError) as error:
            errors.append(f"formula.expression cannot be evaluated: {error}")
            break
        if not math.isclose(actual, expected, rel_tol=tolerance, abs_tol=tolerance):
            errors.append(f"formula test case {index} gives {actual:g}, expected {expected:g}")
    return errors


def validate_brain(brain: Path) -> list[str]:
    """Validate every record and candidate, plus duplicates and related ids across them."""
    errors: list[str] = []
    seen: list[tuple[str, dict[str, Any]]] = []
    for folder, status in STATUSES.items():
        for path, entry in load_entries(brain, folder):
            label = f"{folder}/{path.name}"
            if isinstance(entry, Exception):
                errors.append(f"{label}: malformed JSON ({entry})")
                continue
            errors.extend(f"{label}: {e}" for e in validate_entry(entry, brain, status, path.name))
            if isinstance(entry, dict):
                seen.append((label, entry))
    errors.extend(duplicate_errors(seen))
    trusted_ids = {e.get("id") for label, e in seen if label.startswith("records/")}
    all_ids = {e.get("id") for _, e in seen}
    for label, entry in seen:
        known = trusted_ids if label.startswith("records/") else all_ids
        for related in entry.get("related", []) or []:
            if isinstance(related, str) and related not in known:
                errors.append(f"{label}: related id does not exist: {related}")
    return errors


def duplicate_errors(entries: list[tuple[str, dict[str, Any]]]) -> list[str]:
    errors = []
    for index, (label, entry) in enumerate(entries):
        for other_label, other in entries[:index]:
            if entry.get("id") and entry.get("id") == other.get("id"):
                errors.append(f"{label}: duplicate id also in {other_label}")
            elif str(entry.get("title", "")).strip().lower() == str(other.get("title", "")).strip().lower():
                errors.append(f"{label}: duplicate title also in {other_label}")
            elif similarity(entry_terms(entry), entry_terms(other)) >= NEAR_DUPLICATE:
                errors.append(f"{label}: near-duplicate of {other_label}")
    return errors


def entry_terms(entry: dict[str, Any]) -> set[str]:
    return tokens(f"{entry.get('title', '')} {entry.get('summary', '')}")


# ---------------------------------------------------------------- search


def normalize(values: Iterable[str]) -> set[str]:
    return {v.strip().lower() for v in values if v and v.strip()}


def score_entry(entry: dict[str, Any], query: set[str], stack: set[str]) -> float:
    fields = (
        (3.0, " ".join(entry.get("tasks", []))),
        (3.0, " ".join(entry.get("capabilities", []))),
        (2.0, entry.get("title", "")),
        (1.0, entry.get("summary", "")),
        (0.5, entry.get("applicability", "")),
        (2.0, str((entry.get("source") or {}).get("name", ""))),
        (1.0, str((entry.get("motion") or {}).get("style", ""))),
    )
    score = sum(weight * len(query & tokens(text)) for weight, text in fields)
    if stack:
        score += 1.0 * len(stack & normalize(entry.get("stack", [])))
    return score


def search(
    brain: Path,
    query: str = "",
    stack: Iterable[str] = (),
    capabilities: Iterable[str] = (),
    types: Iterable[str] = (),
    limit: int = 3,
) -> list[tuple[float, dict[str, Any]]]:
    """Rank trusted records. Stack, capability, and type act as filters; text ranks."""
    query_terms = tokens(query)
    stack_set = normalize(stack)
    capability_set = normalize(capabilities)
    type_set = normalize(types)
    results = []
    for _, entry in load_entries(brain, "records"):
        if not isinstance(entry, dict):
            continue
        record_stack = normalize(entry.get("stack", []))
        if stack_set and "any" not in record_stack and not (stack_set & record_stack):
            continue
        if capability_set and not (capability_set & normalize(entry.get("capabilities", []))):
            continue
        if type_set and str(entry.get("type", "")).lower() not in type_set:
            continue
        score = score_entry(entry, query_terms, stack_set)
        if query_terms and score - len(stack_set & record_stack) <= 0:
            continue
        results.append((score, entry))
    results.sort(key=lambda item: (-item[0], item[1].get("id", "")))
    return results[:limit]


def detect_stack(project: Path) -> list[str]:
    found: set[str] = set()
    package = project / "package.json"
    if package.is_file():
        try:
            data = json.loads(package.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = {}
        for section in ("dependencies", "devDependencies", "peerDependencies"):
            for name in data.get(section, {}) or {}:
                if name in STACK_MARKERS:
                    found.add(STACK_MARKERS[name])
                elif name.startswith("@radix-ui/"):
                    found.add("radix")
    if (project / "components.json").is_file():
        found.add("shadcn")
    for manifest in ("pyproject.toml", "requirements.txt"):
        path = project / manifest
        if path.is_file():
            found.add("python")
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            for name in ("django", "fastapi", "flask", "sqlalchemy", "pytest"):
                if re.search(rf"(?m)^\s*[\"']?{name}\b", text) or f'"{name}' in text:
                    found.add(name)
    if (project / "go.mod").is_file():
        found.add("go")
    if (project / "Cargo.toml").is_file():
        found.add("rust")
    return sorted(found)


def render(entry: dict[str, Any], score: float | None = None) -> str:
    provenance = entry.get("provenance", {})
    verification = provenance.get("verification", {})
    lines = [
        f"## {entry['title']}",
        f"id: {entry['id']} | type: {entry['type']} | stack: {', '.join(entry['stack'])}"
        + (f" | score: {score:g}" if score is not None else ""),
        f"capabilities: {', '.join(entry['capabilities'])}",
        "",
        entry["summary"],
        "",
        f"Applies when: {entry['applicability']}",
        "",
        entry["guidance"].strip(),
        "",
        "Limitations:",
        *[f"- {item}" for item in entry["limitations"]],
        "",
        f"Provenance: {provenance.get('source_project')} @ {provenance.get('revision')}"
        f" ({provenance.get('license')}); verified {verification.get('date')} by"
        f" {verification.get('method')}: {verification.get('evidence')}",
    ]
    source = entry.get("source")
    if source:
        line = f"Source: {source['name']} {source['version']} ({source['access']}) {source['url']}"
        lines.append(line + (f" | install: {source['install']}" if source.get("install") else ""))
    motion = entry.get("motion")
    if motion:
        details = [motion["technique"]] + [
            f"{key} {motion[key]}" for key in ("style", "duration_ms", "easing") if motion.get(key)
        ]
        lines.append(f"Motion: {', '.join(map(str, details))}; reduced motion: {motion['reduced_motion']}")
    formula = entry.get("formula")
    if formula:
        notation = f"  ({formula['notation']})" if formula.get("notation") else ""
        lines.append(f"Formula: {formula['expression']}{notation}")
        lines.extend(f"  {name}: {meaning}" for name, meaning in formula["variables"].items())
        lines.append(f"  {len(formula['test_cases'])} worked example(s) checked by validate")
    references = [r.get("path") or r.get("url") for r in entry.get("references", []) or []]
    if references:
        lines.append("References: " + ", ".join(references))
    if entry.get("related"):
        lines.append("Related: " + ", ".join(entry["related"]))
    return "\n".join(lines)


def summary_line(score: float, entry: dict[str, Any]) -> str:
    return f"{score:>5g}  {entry['id']}  [{entry['type']}] {entry['title']} - {entry['summary']}"


# ---------------------------------------------------------------- candidates


def git_output(project: Path, *args: str) -> str:
    try:
        result = subprocess.run(
            ["git", "-C", str(project), *args], capture_output=True, text=True, check=True, timeout=10
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout.strip()


def project_provenance(project: Path) -> dict[str, str]:
    """Source project and revision from Git, without copying credentials from the remote URL."""
    remote = git_output(project, "remote", "get-url", "origin")
    name = re.sub(r"\.git$", "", remote.rstrip("/").split("/")[-1].split(":")[-1]) if remote else ""
    revision = git_output(project, "rev-parse", "--short", "HEAD")
    if revision and git_output(project, "status", "--porcelain"):
        revision += "+uncommitted"
    return {"source_project": name or project.resolve().name, "revision": revision or "unversioned"}


def all_entries_except(brain: Path, skip: Path | None = None) -> list[tuple[str, dict[str, Any]]]:
    entries = []
    for folder in ("records", "candidates", "rejected"):
        for path, entry in load_entries(brain, folder):
            if isinstance(entry, dict) and path != skip:
                entries.append((f"{folder}/{path.name}", entry))
    return entries


def create_candidate(brain: Path, draft: dict[str, Any], project: Path | None, assets: list[Path]) -> tuple[Path | None, list[str]]:
    entry = dict(draft)
    entry.pop("approval", None)
    entry["schema"] = SCHEMA_VERSION
    entry["status"] = "candidate"
    entry.setdefault("created", today())
    provenance = dict(entry.get("provenance") or {})
    if project is not None:
        for key, value in project_provenance(project).items():
            provenance.setdefault(key, value)
    entry["provenance"] = provenance

    entry_id = str(entry.get("id", ""))
    if not ID_PATTERN.match(entry_id):
        return None, ["id must be lowercase kebab-case"]
    copied: list[Path] = []
    for asset in assets:
        if not asset.is_file():
            return None, [f"asset does not exist: {asset}"]
        if asset.name.startswith(".env"):
            return None, [f"refusing to store an environment file: {asset.name}"]
    for asset in assets:
        target = brain / "assets" / entry_id / asset.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(asset, target)
        copied.append(target)
        entry.setdefault("references", []).append({"path": target.relative_to(brain).as_posix()})

    errors = validate_entry(entry, brain, "candidate")
    existing = all_entries_except(brain)
    errors.extend(e.split(": ", 1)[1] for e in duplicate_errors(existing + [("new", entry)]) if e.startswith("new: "))
    known = {e.get("id") for _, e in existing}
    errors.extend(f"related id does not exist: {r}" for r in entry.get("related", []) or [] if r not in known)
    if errors:
        for path in copied:
            path.unlink(missing_ok=True)
        return None, errors
    path = brain / "candidates" / f"{entry_id}.json"
    write_entry(path, entry)
    return path, []


def promote(brain: Path, entry_id: str, approved_by: str) -> tuple[Path | None, list[str]]:
    source = brain / "candidates" / f"{entry_id}.json"
    if not source.is_file():
        return None, [f"no candidate named {entry_id}"]
    if not approved_by.strip():
        return None, ["--approved-by must name the person who approved this candidate"]
    entry = json.loads(source.read_text(encoding="utf-8"))
    entry["status"] = "trusted"
    entry["approval"] = {"approved_by": approved_by.strip(), "date": today()}
    errors = validate_entry(entry, brain, "trusted", source.name)
    trusted = [(f"records/{p.name}", e) for p, e in load_entries(brain, "records") if isinstance(e, dict)]
    errors.extend(e.split(": ", 1)[1] for e in duplicate_errors(trusted + [("new", entry)]) if e.startswith("new: "))
    trusted_ids = {e.get("id") for _, e in trusted}
    errors.extend(f"related record is not trusted yet: {r}" for r in entry.get("related", []) or [] if r not in trusted_ids)
    if errors:
        return None, errors
    target = brain / "records" / source.name
    write_entry(target, entry)
    source.unlink()
    return target, []


def reject(brain: Path, entry_id: str, reason: str) -> Path | None:
    source = brain / "candidates" / f"{entry_id}.json"
    if not source.is_file():
        return None
    entry = json.loads(source.read_text(encoding="utf-8"))
    entry["status"] = "rejected"
    if reason:
        entry["rejected_reason"] = reason
    target = brain / "rejected" / source.name
    write_entry(target, entry)
    source.unlink()
    return target


# ---------------------------------------------------------------- CLI


def read_draft(source: str) -> dict[str, Any]:
    text = sys.stdin.read() if source == "-" else Path(source).read_text(encoding="utf-8")
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("draft must be a JSON object")
    return data


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--brain", help="Brain directory (default: $PROJECT_BRAIN_HOME or ~/.project-brain)")
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("init", help="Create the brain folders if they are missing")

    def add_search_options(sub: argparse.ArgumentParser) -> None:
        sub.add_argument("task", nargs="*", default=[], help="Task description to match (quotes optional)")
        sub.add_argument("--stack", action="append", default=[], help="Stack filter (repeatable)")
        sub.add_argument("--capability", action="append", default=[], help="Capability filter (repeatable)")
        sub.add_argument("--type", action="append", default=[], choices=TYPES, help="Type filter (repeatable)")
        sub.add_argument("--limit", type=int, default=3)
        sub.add_argument("--budget", type=int, default=6000, help="Maximum characters printed with --full")
        sub.add_argument("--json", action="store_true", help="Print matching records as JSON")

    found = commands.add_parser("search", help="Rank trusted records by task, stack, capability, and type")
    add_search_options(found)
    found.add_argument("--full", action="store_true", help="Print full records instead of one line each")

    recall = commands.add_parser("recall", help="Search with the project's detected stack and print full records")
    add_search_options(recall)
    recall.add_argument("--project", default=".", help="Project directory whose stack is detected")

    show = commands.add_parser("show", help="Print one record or candidate")
    show.add_argument("id")

    listing = commands.add_parser("list", help="List records (default), candidates, or rejected entries")
    listing.add_argument("folder", nargs="?", default="records", choices=("records", "candidates", "rejected"))

    commands.add_parser("validate", help="Validate every record and candidate")

    assets = commands.add_parser("assets", help="Print absolute paths of a trusted record's stored files")
    assets.add_argument("id")

    candidate = commands.add_parser("candidate", help="Add a proposed lesson to the candidate inbox")
    candidate.add_argument("draft", help="JSON draft file, or - for standard input")
    candidate.add_argument("--project", help="Fill missing source_project and revision from this Git project")
    candidate.add_argument("--asset", action="append", default=[], type=Path, help="File to store with the entry")

    promoted = commands.add_parser("promote", help="Approve a candidate as a trusted record")
    promoted.add_argument("id")
    promoted.add_argument("--approved-by", required=True, help="Person who explicitly approved it")

    rejected = commands.add_parser("reject", help="Move a candidate to rejected/ so it is not proposed again")
    rejected.add_argument("id")
    rejected.add_argument("--reason", default="")
    return parser


def print_errors(title: str, errors: list[str]) -> int:
    print(title, file=sys.stderr)
    for error in errors:
        print(f"- {error}", file=sys.stderr)
    return 1


def print_results(results: list[tuple[float, dict[str, Any]]], full: bool, as_json: bool, budget: int) -> None:
    if as_json:
        print(json.dumps([dict(entry, score=score) for score, entry in results], indent=2, ensure_ascii=False))
        return
    if not results:
        print("No matching trusted records.")
        return
    if not full:
        for score, entry in results:
            print(summary_line(score, entry))
        return
    used = 0
    for score, entry in results:
        block = render(entry, score)
        if used and used + len(block) > budget:
            print(f"\n(more matches omitted to stay within {budget} characters; use show <id>)")
            break
        print(("\n" if used else "") + block)
        used += len(block)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    brain = brain_home(args.brain)

    if args.command == "init":
        for folder in SUBDIRS:
            (brain / folder).mkdir(parents=True, exist_ok=True)
        print(f"Project brain ready at {brain}")
        return 0

    if not (brain / "records").is_dir():
        message = f"No project brain at {brain}. Run: project_brain.py init"
        if args.command in ("search", "recall"):
            print(message)
            return 0
        print(message, file=sys.stderr)
        return 1

    if args.command in ("search", "recall"):
        stack = list(args.stack)
        if args.command == "recall":
            detected = detect_stack(Path(args.project).expanduser())
            stack = stack or detected
            print(f"Project brain: {brain} | detected stack: {', '.join(detected) or 'none'}")
        results = search(brain, " ".join(args.task), stack, args.capability, args.type, args.limit)
        print_results(results, args.command == "recall" or args.full, args.json, args.budget)
        return 0

    if args.command == "assets":
        path = brain / "records" / f"{args.id}.json"
        if not path.is_file():
            return print_errors("No trusted record:", [args.id])
        entry = json.loads(path.read_text(encoding="utf-8"))
        files = [brain / r["path"] for r in entry.get("references", []) if "path" in r]
        for file in files:
            print(file)
        if entry.get("source", {}).get("install"):
            print(f"install: {entry['source']['install']}")
        if not files and not entry.get("source", {}).get("install"):
            print("This record has no stored files.")
        return 0

    if args.command == "show":
        for folder in ("records", "candidates", "rejected"):
            path = brain / folder / f"{args.id}.json"
            if path.is_file():
                entry = json.loads(path.read_text(encoding="utf-8"))
                print(f"[{folder}]\n{render(entry)}")
                return 0
        print(f"No entry named {args.id}", file=sys.stderr)
        return 1

    if args.command == "list":
        entries = load_entries(brain, args.folder)
        for path, entry in entries:
            title = entry.get("title", "") if isinstance(entry, dict) else "(malformed)"
            print(f"{path.stem}  {title}")
        if not entries:
            print(f"No entries in {args.folder}/.")
        return 0

    if args.command == "validate":
        errors = validate_brain(brain)
        if errors:
            return print_errors("Project brain validation failed:", errors)
        records = len(load_entries(brain, "records"))
        candidates = len(load_entries(brain, "candidates"))
        print(f"Project brain validation passed: {records} records, {candidates} candidates.")
        return 0

    if args.command == "candidate":
        try:
            draft = read_draft(args.draft)
        except (OSError, ValueError) as error:
            return print_errors("Could not read the draft:", [str(error)])
        project = Path(args.project).expanduser() if args.project else None
        path, errors = create_candidate(brain, draft, project, args.asset)
        if errors:
            return print_errors("Candidate rejected by validation:", errors)
        print(f"Candidate added: {path}")
        print("It is not trusted until a person approves it: project_brain.py promote <id> --approved-by <name>")
        return 0

    if args.command == "promote":
        path, errors = promote(brain, args.id, args.approved_by)
        if errors:
            return print_errors("Promotion refused:", errors)
        print(f"Promoted to trusted record: {path}")
        return 0

    if args.command == "reject":
        path = reject(brain, args.id, args.reason)
        if path is None:
            return print_errors("Reject failed:", [f"no candidate named {args.id}"])
        print(f"Moved to {path}")
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
