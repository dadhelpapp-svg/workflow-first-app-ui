# Project brain

The project brain is a local, file-based store of verified lessons and assets from earlier projects. Agents recall from it automatically before application work, and they propose new candidates automatically after verified work. Nothing becomes trusted, published, or deployed without a person's explicit approval.

The helper is [`scripts/project_brain.py`](../scripts/project_brain.py). It uses only the Python standard library: no embeddings, database, service, or network access.

## Layout

The brain lives outside every project, at `~/.project-brain` by default (override it with `PROJECT_BRAIN_HOME` or `--brain`). Keep it private. To share it across devices, make it a private Git repository.

| Folder | Contents | Searched |
| --- | --- | --- |
| `records/` | Trusted records, each with an approval | Yes |
| `candidates/` | The inbox of proposed lessons | No |
| `rejected/` | Declined candidates, kept so they are not proposed again | No |
| `assets/<id>/` | Files referenced by an entry | Through its entry |

## Record format

One JSON file per entry, named `<id>.json`. Unknown fields are rejected.

```json
{
  "schema": 1,
  "id": "optimistic-inline-row-edit",
  "type": "pattern",
  "title": "Optimistic inline row edits in data tables",
  "summary": "Edit a cell in place, roll back on a failed save, and keep focus on the row.",
  "tasks": ["inline edit table row", "editable data grid"],
  "stack": ["react", "tanstack-query"],
  "capabilities": ["optimistic-update", "data-table"],
  "applicability": "Tables whose rows map one-to-one to a mutable server resource.",
  "guidance": "The concrete, verified detail, at most 4,000 characters.",
  "limitations": ["Not for bulk edits that need a server-side transaction."],
  "references": [{"path": "assets/optimistic-inline-row-edit/useOptimisticRow.ts"}],
  "related": [],
  "provenance": {
    "source_project": "orders-console",
    "revision": "abc1234",
    "license": "MIT",
    "verification": {"method": "Playwright test", "evidence": "edit-row.spec.ts passed at abc1234", "date": "2026-12-10"}
  },
  "status": "candidate",
  "created": "2026-12-10"
}
```

- `type` is one of `pattern`, `component`, `component-library`, `animation`, `theme`, `equation`, `functionality`, `asset`, `pitfall`, or `workflow`.
- `stack` lists the technologies the record needs. Use `["any"]` for stack-independent records.
- `license` is the license of the source, or `proprietary` for your own unlicensed code. Check it before copying a referenced asset.
- Trusted records also carry `"approval": {"approved_by": "<name>", "date": "YYYY-MM-DD"}`, which only `promote` adds.

## Component libraries, components, animations, themes, equations, and functionality

These records exist so an agent reuses a proven library, component, animation, look, formula, or feature instead of inventing one. Each must point at something concrete:

- `component-library` needs a `source`: `{"name", "url", "version", "access", "install"?}`, where `access` is `free`, `paid`, `mixed`, or `user-licensed`. Record which items you actually used when access is `mixed`.
- `component` needs a stored file (`--asset`) or a `source`.
- `animation` needs `motion`: `{"technique", "reduced_motion", "style"?, "duration_ms"?, "easing"?}`, where `technique` is `css`, `waapi`, `svg`, `canvas`, or `library`, and `reduced_motion` says what happens under `prefers-reduced-motion`. It also needs a stored file or a `source`, and a `library` technique needs a `source`.
- `theme` is a visual system a new app starts from: design tokens (colors, fonts, spacing, radius, shadows), the component-library token mapping, and base component classes. It needs a stored stylesheet or a `source`. Give the user's default look the `house-theme` capability; the [design pass](design-pass.md) starts new apps from it.
- `functionality` is a reusable feature implementation, such as a CSV export or an undo stack. It needs a stored file or a `source`.
- `equation` needs `formula`: `{"expression", "variables", "test_cases", "notation"?, "tolerance"?}`. `expression` is plain Python arithmetic (numbers, input names, `+ - * / // % **`, `pi`, `e`, and `abs min max round sqrt exp log log10 sin cos tan atan2 floor ceil hypot`). `variables` gives each input's meaning and unit. `validate` evaluates every worked example in `test_cases`, so a wrong formula cannot become trusted. Store the project's implementation with `--asset` when one exists.

```json
"source": {"name": "ReUI", "url": "https://reui.io/docs/data-grid", "version": "registry 2026-12-01", "access": "mixed", "install": "npx shadcn@latest add @reui/data-grid"},
"motion": {"technique": "css", "style": "subtle", "duration_ms": 200, "reduced_motion": "The pill jumps to the active tab without a transition."},
"formula": {
  "expression": "round(subtotal_cents * rate_bps / 10000)",
  "notation": "tax = round(subtotal × rate)",
  "variables": {"subtotal_cents": "order subtotal in integer cents", "rate_bps": "tax rate in basis points"},
  "test_cases": [{"inputs": {"subtotal_cents": 1999, "rate_bps": 825}, "expected": 165}]
}
```

`assets <id>` prints the absolute paths of a trusted record's stored files and its install command, so the agent copies or installs the real thing. Before reuse, still check the current license and free or paid status as [`component-sources.md`](component-sources.md) requires, and adapt the code to the project's tokens and components. A recalled animation's `style` does not replace asking the user for a style when none is set for the project.

## Commands

```sh
brain="python ~/.claude/skills/workflow-first-app-ui/scripts/project_brain.py"
$brain init                                        # create the folders (idempotent)
$brain recall "add inline editing to the orders table" --project .
$brain search "autosave" --stack vue --capability autosave --type workflow --full
$brain show <id>
$brain search "data grid" --type component-library
$brain assets <id>                                 # stored files and install command
$brain candidate draft.json --project . [--asset path/to/file]
$brain list candidates
$brain promote <id> --approved-by "<name>"         # only after explicit approval
$brain reject <id> --reason "too project-specific"
$brain validate
```

`recall` detects the project's stack from `package.json`, `components.json`, Python manifests, `go.mod`, and `Cargo.toml`. It excludes records for other stacks and prints at most three full records within a 6,000-character budget. `--stack` overrides the detected stack. `candidate` fills a missing `source_project` and `revision` from the project's Git state (`+uncommitted` marks a dirty tree).

## Agent workflow

1. **Recall.** Before building or changing application behavior, run `recall` with the task. Apply only the results that fit the current stack and design system. The current project's code and instructions win over a record.
2. **Implement and verify** using the normal lifecycle in [`development-standard.md`](development-standard.md).
3. **Propose.** After verification, create a candidate for each genuinely reusable, non-obvious discovery, and list the candidates in the report. Skip routine or generic advice, unverified ideas, secrets, and customer or personal data.
4. **Approve.** Run `promote` only when the user explicitly approves that candidate. Recall and candidates never authorize publishing, deployment, or external changes.

## Validation

`validate` checks every record and candidate, and `candidate` and `promote` refuse entries that would fail. Validation catches:

- malformed JSON, unknown or missing fields, bad ids, types, dates, and length limits;
- missing source project, revision, license, or verification evidence, and evidence too vague to check;
- duplicate ids or titles, and near-duplicate titles and summaries, including previously rejected candidates;
- broken or escaping asset paths, non-HTTPS URLs, and `related` ids that do not exist;
- libraries without a source, components, animations, or functionality with nothing to fetch, animations without reduced-motion behavior, and equations whose worked examples do not hold;
- secret-like content in entries and referenced files; and
- generic advice such as "follow best practices".

## Enable it in a project

Install the skill (see [`portable-bootstrap.md`](portable-bootstrap.md)), run `project_brain.py init` once per device, then bootstrap each project:

```sh
python ~/.claude/skills/workflow-first-app-ui/scripts/bootstrap_project.py /path/to/project
```

The bootstrap adds a marked project-brain block to the project's `AGENTS.md`, which `CLAUDE.md` imports with `@AGENTS.md`, so Claude Code and Codex follow the same workflow. Running it again changes nothing, and `--check` fails if the block is missing.
