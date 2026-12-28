# Changelog

All notable changes to this repository are documented here.

## [2.9.0] - 2026-12-28

### Added

- Claude Code plugin packaging: `.claude-plugin/plugin.json`, and a marketplace file so the repository can be added with `/plugin marketplace add`.
- A finish check in the plugin (`hooks/hooks.json`, `scripts/screenshot_gate.mjs`). If screen files changed in the session and there is no newer desktop (1440 × 900) and phone (390 × 844) screenshot, Claude is sent back once. It ignores non-screen files, changes from before the session, and commits from the default branch. CI tests it on Linux and Windows.

### Changed

- Guides and the project bootstrap block use `<skill-folder>`, which `SKILL.md` resolves, instead of a fixed `~/.claude/skills` path. Projects bootstrapped earlier keep the old path until their project-brain block is replaced.

## [2.8.0] - 2026-12-19

### Changed

- The design pass no longer waits on the user to pick a look. The agent chooses the theme, app shell, page patterns, and component styles from the project's design system, the user's house records, and per-app-type conventions, records each choice with a reason, and offers the theme, layout, and new component style pickers only when the user wants to choose.

### Added

- Component styles (buttons, cards, tables, inputs, status badges, active menu item, density) as a third design axis, with house defaults and a component style picker.
- A "Remove the AI-default look" review in the design pass covering every screen and state, with a list of generic patterns to remove.

## [2.7.0] - 2026-12-19

### Added

- Theme and layout pickers in the design pass (`references/design-pass.md`). During planning, the agent shows the user a theme picker and a layout picker (app shell plus per-screen page pattern) and records their picks before screen code, or builds a similar picker on the app's own screen when the shared ones can't be reached or don't fit. Includes a reviewed table of free layout sources and their licences.

### Changed

- The design-pass plan's Layout row names the picked app shell and page pattern. `SKILL.md` mentions the pickers.

## [2.6.0] - 2026-12-18

### Added

- A required design pass for user-facing work, in `references/design-pass.md`. Before any screen code, the plan names the visual system and, for each screen, its primary action, layout, components (with their project-brain or project source), states, and phone layout. UI work is not done until every new or changed screen has a desktop (1440 × 900) and phone (390 × 844) screenshot compared against the shared look, with mismatches fixed or reported.
- A `theme` record type in the project brain for a reusable visual system (tokens, fonts, component-library mapping, base classes). It needs a stored stylesheet or a source. New apps without a design system start from the trusted theme with the `house-theme` capability instead of blank CSS.
- Design-plan sections in `templates/PROJECT_BRIEF.md` and `templates/CLAUDE_HANDOFF.md`.

### Changed

- `SKILL.md`, the development standard, the verification gate matrix, and the design guide require the design pass.

## [2.5.0] - 2026-12-11

### Added

- A local, file-based project brain. `scripts/project_brain.py` stores reusable records as JSON outside the project (`~/.project-brain` by default), searches them by task, stack, capability, and type, and keeps agent-proposed lessons in a candidate inbox until `promote --approved-by` records an explicit approval.
- Project-brain validation for malformed records, duplicates and near-duplicates, missing provenance, broken references, secret-like content, and generic advice.
- `equation` and `functionality` record types. Equations store an arithmetic expression, variable meanings and units, and worked examples that validation evaluates with a restricted evaluator; functionality records need a stored implementation or source.
- `component-library` and `animation` record types. Libraries record their source, version, access (free, paid, mixed, or user-licensed), and install command; animations record technique, style, timing, and reduced-motion behavior; and `assets <id>` prints a record's stored files so agents reuse them instead of inventing new ones.
- `references/project-brain.md`, with routing from `SKILL.md`, `AGENTS.md`, and the development standard.
- A stdlib `unittest` suite in `tests/`, run in CI.

### Changed

- `scripts/bootstrap_project.py` also adds a marked project-brain block to a project's `AGENTS.md`, and `--check` requires it. Rerun the bootstrap in projects bootstrapped before 2.5.0.

## [2.3.0] - 2026-11-30

### Added

- Google Chrome's [Modern Web Guidance](https://github.com/GoogleChrome/modern-web-guidance) (Apache-2.0) in `references/tool-routing.md` as a recommended conditional reference for current native HTML, CSS, and client-side JavaScript patterns, with Claude Code and Codex plugin install commands and its telemetry opt-out.
- `SKILL.md` tells the agent to search Modern Web Guidance, when installed, before hand-writing a platform capability or adding a dependency for one.

## [2.0.0] - 2026-11-28

This release combines the end-to-end consolidation from pull request #1 with the Claude Code migration (1.2.0) and Spec Kit standard (1.3.0). The migrated handoff, browser-testing, setup-checklist, Spec Kit, and example files are kept.

### Changed

- Expanded the skill from UI-only guidance into an end-to-end application-development workflow while keeping the `workflow-first-app-ui` name and install paths.
- Made credible existing-system research a required gate before greenfield scaffolding.
- Rewrote `references/verification.md` as proportional quality gates with a live-proof boundary.
- Merged `references/lessons-learned.md` into the new design guide and development standard.
- The install helpers now validate the installed skill.
- `agents/openai.yaml` allows implicit invocation in Codex.

### Added

- `references/development-standard.md`, the canonical lifecycle.
- `references/existing-system-research.md`, `references/design-guide.md`, `references/tool-routing.md`, `references/portable-bootstrap.md`, and `references/source-audit.md`.
- A motion rule in the design guide: animate one shared selection indicator, prefer CSS or the Web Animations API before an animation library, and honor reduced motion.
- `scripts/bootstrap_project.py` and `templates/PROJECT_BRIEF.md`. The bootstrap adds a managed `AGENTS.md` block and a `CLAUDE.md` import of `@AGENTS.md`, with a `--check` mode for CI.
- BoardUI in the reviewed component sources.
- An existing-system research section in the Claude handoff template.
- Validation for the research, authorization, canonical-guide, bootstrap, and `CLAUDE.md` import invariants.

## [1.3.0] - 2026-11-27

### Added

- `SPEC_DRIVEN_DEVELOPMENT.md`, an optional standard for using GitHub Spec Kit in application projects with both Claude Code and Codex, mapping its steps onto the workflow-first skill, verification, and handoff standards.
- `templates/SPEC_KIT_CONSTITUTION.md`, a `/speckit-constitution` seed derived from these standards.

### Changed

- `AGENTS.md`, `SKILL.md`, the handoff standard and template, the setup checklist, and the README point to the Spec Kit standard where it applies.

## [1.2.0] - 2026-11-27

### Added

- `CLAUDE.md`, which imports `AGENTS.md` so Claude Code and Codex share one set of defaults.
- Claude Code install path (`~/.claude/skills/workflow-first-app-ui`) and `/workflow-first-app-ui` invocation.
- `--codex`/`--all` (shell) and `-Target Codex|All` (PowerShell) install options.
- Claude Code Playwright MCP setup (`claude mcp add`) and a project `.mcp.json` example.

### Changed

- The install helpers now default to Claude Code. Codex users should pass `--codex` or `-Target Codex`.
- Renamed `CHAT_TO_CODEX_HANDOFF.md` to `CHAT_TO_CLAUDE_HANDOFF.md` and `templates/CODEX_HANDOFF.md` to `templates/CLAUDE_HANDOFF.md`, and retargeted the handoff wording to Claude Code.
- Codex setup remains documented alongside Claude Code; `agents/openai.yaml` is unchanged.

## [1.1.0] - 2026-11-22

### Added

- Chat-to-Codex project handoff standard and reusable handoff template.
- Minimum project setup and security/privacy checklists.
- New-project and existing-project handoff examples.
- Cross-platform install/update helpers.
- Deterministic repository validation and GitHub Actions automation.
- Contribution guidance, repository scope, and source-review metadata.

### Changed

- Clarified the boundary between the UI skill and the broader supporting standards bundle.
- Refreshed the external component-source review notes.

## [1.0.0] - 2026-11-21

### Added

- Initial workflow-first application UI skill.
- Component-source, verification, and lessons-learned references.
- Global software-design and Playwright MCP browser-testing standards.
