---
name: workflow-first-app-ui
description: Take software from a short product request to a tested, handoff-ready application while preserving existing systems and design. Use for greenfield or existing app work that needs baseline research, reusable UI components, implementation, UI quality, verification, and release discipline.
---

# Workflow-first application development

Turn the user's request into the smallest complete, credible application outcome. Prefer evidence and working software over speculative scaffolding. Preserve an existing system, and a design system the user already values, when one exists.

## Skill folder

This skill's files are in `${CLAUDE_SKILL_DIR}`. Where a reference or a project's `AGENTS.md` says `<skill-folder>`, use that path. If the line above still shows a variable name instead of a path, `<skill-folder>` is the folder that holds this `SKILL.md`. Use `python3` where `python` is not available.

## Start from project authority

Read applicable `CLAUDE.md` and `AGENTS.md`, the dirty worktree, current architecture, package scripts, tests, design files, and recent acceptance evidence. Project rules and an implemented design system outrank this skill. Do not repeat completed, current, evidence-backed work.

Define the primary user workflow, acceptance criteria, non-goals, data and authorization boundaries, and the minimum proof needed. Ask only when a missing product choice would materially change the result.

Read [`references/development-standard.md`](references/development-standard.md) for the canonical lifecycle and stopping conditions.

Before building or changing application behavior, recall relevant trusted records from the local project brain, and apply only those that fit the current stack and design system. After the work is verified, propose genuinely reusable discoveries as candidates; promote one only on the user's explicit approval. See [`references/project-brain.md`](references/project-brain.md).

When starting from an originating-chat handoff or preparing a new project, use [CHAT_TO_CLAUDE_HANDOFF.md](CHAT_TO_CLAUDE_HANDOFF.md) and [PROJECT_SETUP_CHECKLIST.md](PROJECT_SETUP_CHECKLIST.md) only when that setup context is relevant. If the project uses GitHub Spec Kit, treat its constitution and the current `specs/<feature>/` spec, plan, and tasks as the feature's requirements, and see [SPEC_DRIVEN_DEVELOPMENT.md](SPEC_DRIVEN_DEVELOPMENT.md).

## Research before greenfield code

Before selecting a stack or scaffolding a new system, inspect reusable local projects and credible existing repositories. Compare viable candidates against the actual workflow, license, maintenance, security posture, compatibility, accessibility, and cost of adoption. Popularity is supporting evidence, not proof of quality.

Record whether the candidate is a baseline, bounded donor, design reference, or rejected option. Never execute an unfamiliar installer or import a template before reviewing its license, scripts, dependencies, and architectural assumptions.

For the research record and credibility gate, read [`references/existing-system-research.md`](references/existing-system-research.md). For the verified "unslop" identification, read [`references/source-audit.md`](references/source-audit.md).

## Design around the real workflow

User-facing work gets a design pass. Before writing any screen code, put a design section in the plan: the visual system (the project's own, or for a new project the user's shared look, the trusted `house-theme` record in the project brain, instead of blank CSS), and for each screen its primary action, layout, the brain or project components it uses, its states, and its phone layout. Choose the theme, layout, and component styles yourself from the user's house records and the conventions for the kind of app, without waiting on the user; offer the pickers only when they want to choose. Before calling UI work done, review every screen and state and remove the AI-default look. Read [`references/design-pass.md`](references/design-pass.md) for the steps.

For user-facing work, inspect the current product before proposing a visual direction. If the user likes the current UI, preserve its visual language and interaction model. Select components in this order:

1. Reuse or compose existing project components.
2. Use the project's established component source or official framework primitives (for compatible React projects, shadcn-compatible primitives).
3. Use a verified free component from a compatible registry; see [`references/component-sources.md`](references/component-sources.md).
4. Build a small original component that follows the existing tokens and APIs.

Import the smallest useful unit and preserve routing, state, permissions, data ownership, and domain commands. Use full dashboard templates as references or bounded donors. Verify the current license and free/paid status before copying code, and do not reproduce premium components from screenshots or previews.

Operational interfaces should lead with current work, exceptions, and next actions. Make summaries traceable to the records behind them. Treat mobile as prioritization and reflow, not a scaled desktop. Include loading, empty, error, permission-limited, and recovery states. Do not invent metrics, testimonials, capabilities, or production readiness.

Read [`references/design-guide.md`](references/design-guide.md) for the portable design defaults, including motion, and [`references/tool-routing.md`](references/tool-routing.md) before selecting an external design or verification tool. Use Hallmark or another installed design-review skill when its scope applies, and use browser inspection for rendered behavior; neither replaces application tests. When Modern Web Guidance is installed, search it before hand-writing HTML, CSS, or client-side JavaScript for a platform capability or adding a dependency for one.

## Implement in bounded slices

Choose a thin vertical slice that reaches a user-visible or API-observable outcome. Keep business transitions in testable domain or service boundaries. Reuse tokens for color, type, spacing, radius, focus, status, and motion, and adapt imported markup to existing component APIs. Preserve compatibility deliberately. Add dependencies only when their benefit exceeds integration and maintenance cost.

When the project is not yet runnable, create only the baseline needed for the first workflow: package manifest, source and test structure, safe environment example, documented commands, smallest useful route or endpoint, and fictional fixtures. Do not fabricate credentials or connect production data.

## Prove the result

Run the checks that protect the changed behavior. A normal application gate includes relevant type, unit, business-rule, schema or contract, build, and lint checks. A UI change also needs a rendered primary workflow at representative desktop and mobile widths, keyboard and focus checks, console and failed-request inspection, and affected state coverage.

UI work is not done until every new or changed screen has a screenshot at desktop (1440 × 900) and phone (390 × 844) size that has been compared against the shared look or the existing app, with mismatches fixed or reported. Save them in `.design-check/` at the repository root; the plugin's finish check looks there. If the screens cannot be rendered, report the UI task as not done.

Live integrations require live staging or deployed evidence when that proof is in scope and authorized; local mocks do not prove an external service worked. Read [`references/verification.md`](references/verification.md) before substantial or release-bound work, and [BROWSER_TESTING.md](BROWSER_TESTING.md) for the Playwright MCP setup and reporting standard.

Do not claim accessibility, production readiness, or workflow completion from a static code scan alone.

## Hand off or release

Report changed behavior, reused and external sources with license provenance, exact checks run, browser or live evidence including the desktop and phone screenshots, known risks, and unverified states. Keep commits focused and review the final diff for secrets and unrelated changes.

Prepare a branch and pull request when requested. Merging, production deployment, publishing, paid resources, external messages, and production data changes still require explicit authorization. Use [`references/portable-bootstrap.md`](references/portable-bootstrap.md) only for installation, cross-device setup, or a new handoff.
