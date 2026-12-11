## Software design defaults

For software projects, prioritize clean, professional, functional UI/UX around the user's primary workflows. Prefer reusable components, consistent design tokens, clear information hierarchy, compact layouts, intuitive navigation, and responsive desktop/mobile behavior.

For compatible React applications, use Shadcn UI Kit as a component reference and reuse existing project components before adding new ones. Use the installed Hallmark skill for meaningful design work, design audits, accessibility, and responsive quality checks when its scope applies. Use the configured Playwright MCP server for interactive browser inspection, responsive checks, console review, and workflow verification.

Preserve business logic during interface changes. Validate meaningful changes with appropriate automated tests and observable UI checks. Browser checks complement rather than replace unit, business-rule, schema-contract, and type checks. Avoid unnecessary dependencies and unrelated changes. Never remove or weaken functionality merely to satisfy subjective design advice.

Before greenfield code, inspect local systems and compare credible maintained baselines, and record the choice or why none fits. The canonical end-to-end lifecycle is in [references/development-standard.md](references/development-standard.md).

These are defaults, not mandatory technology choices. Project-level instructions and established project design systems take precedence.

## Project brain default

For application work, recall relevant trusted records from the local project brain before implementing, and propose verified, reusable discoveries as candidates afterward. Never promote a candidate without the user's explicit approval. See [references/project-brain.md](references/project-brain.md).

## Chat-to-Claude handoff default

Before handing a software project to Claude Code, the originating chat should complete as much safe discovery, decision-making, and initial setup as its tools and authorization allow. For a new project, the minimum target is a coherent, runnable baseline with the framework, basic structure, scripts, environment example, smallest useful route or workflow, and baseline checks established.

The handoff should be compact and execution-ready so Claude Code can continue instead of repeating completed work. Follow [CHAT_TO_CLAUDE_HANDOFF.md](CHAT_TO_CLAUDE_HANDOFF.md) for the preparation checklist, required handoff packet, safety boundaries, and Claude starting behavior.

## Spec-driven development default

For a substantial new feature or application where requirements are still ambiguous, prefer a written specification and plan before implementation. When a project uses GitHub Spec Kit, follow its constitution and `specs/` artifacts and use its commands (`/speckit-*` in Claude Code, `$speckit-*` in Codex). Do not add Spec Kit to a project that has not chosen it, and do not use it for small fixes. See [SPEC_DRIVEN_DEVELOPMENT.md](SPEC_DRIVEN_DEVELOPMENT.md).
