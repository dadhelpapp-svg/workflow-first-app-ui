# Design and verification tool routing

Use external tools by role. Do not install several broad visual-direction systems and let them compete over the same interface. Project instructions and an implemented design system remain authoritative.

Last reviewed: 2026-11-29. Repository activity, stars, licenses, pricing, and install behavior can change; verify them again before adoption.

| Source | Decision | Appropriate role | Important boundary |
| --- | --- | --- | --- |
| [Vercel Web Design Guidelines](https://github.com/vercel-labs/agent-skills) | Core, conditional | Code-level web UI, accessibility, and usability review when that audit is in scope | Review guidance, not a generative design system or a substitute for rendered testing. Use the installed copy and refresh its current rules as its own instructions require. |
| [Playwright MCP](https://github.com/microsoft/playwright-mcp) | Core verification | Exercise real workflows, responsive viewports, keyboard behavior, console output, requests, and screenshots | Browser evidence complements unit, domain, schema, contract, type, and build checks; it does not replace them. |
| [Impeccable](https://github.com/pbakaus/impeccable) | Preferred optional audit and polish tool | Narrow critique, audit, polish, and detector passes on an existing interface | Pin or record the version and review installers, hooks, telemetry, and automation behavior. Do not use live-edit mode on a deployed site or bypass normal safeguards. |
| [Awesome Design MD](https://github.com/VoltAgent/awesome-design-md) | Optional reference library | Compare documented visual systems and derive a project-owned `DESIGN.md` | Treat brand files as references. Do not blindly copy another company's identity, trademarks, or product-specific rules. |
| [Unslop](https://github.com/heydamir/unslop) | Explicit-use redesign aid | Structured diagnosis and redesign of an existing generic-looking interface | Its CC BY 4.0 license requires attribution. It overlaps broad redesign tools, so select it deliberately instead of stacking it with Hallmark, Taste Skill, or an Impeccable redesign pass. |
| [Taste Skill](https://github.com/Leonxlnx/taste-skill) | Optional visual-direction system | Greenfield marketing or company sites that need an explicitly chosen art direction | Broad scope, hooks, runtime requirements, and a large asset surface make it unsuitable as a silent global default. Review and pin before installation. |
| [Emil Kowalski's skills](https://github.com/emilkowalski/skills) | Vendored conditional motion and interaction specialist | Reviewing, adding, or removing animation and interaction polish (for example `review-animations`, `animation-performance`, `remove-animations`, `break-ui`) on an interface whose visual direction is already set | MIT, attribution kept in [`../vendor/emilkowalski-skills/LICENSE`](../vendor/emilkowalski-skills/LICENSE). All 20 skills are vendored at the commit in `upstream.json` and installed by the helpers; check for updates with `python scripts/vendor_skills.py --check`. Its `pick-ui-library` and `prototype` skills do not override the component-selection order in `SKILL.md`, and `learn-taste` writes to `DESIGN.md`, so confirm the project owns that file. Honor reduced motion. When the work creates animated or illustrated content without a chosen style, ask the user to pick one first; see [`animation-styles.md`](animation-styles.md). |
| [Transitions](https://github.com/Jakubantalik/transitions.dev) | Conditional motion specialist | A project that specifically needs transition design or bounded motion recipes | Honor reduced motion. Verify the free/Pro boundary and redistribution terms. Hosted source-fix services require explicit approval and a privacy review. |
| [BoardUI](https://github.com/BoardUI/boardui) | Conditional baseline or component donor | New Next.js and Tailwind v4 dashboards or agentic interfaces whose stack matches | It is a UI library with free and paid surfaces, not universal project authority. Verify the exact item and do not introduce a second component system into an established application. |
| [Figma MCP server](https://developers.figma.com/docs/figma-mcp-server/) | Conditional design-source tool | Reading frames, variables, components, and Code Connect mappings from a Figma file the project actually designs in | Official remote server at `https://mcp.figma.com/mcp` with Figma OAuth. Needs a Full or Dev seat for practical use (View and Collab seats get a small monthly allowance) and has per-seat daily and per-minute limits. Generated code is a starting point: map it onto existing project components and tokens, and never treat a design file as authority over implemented business rules. Not useful without a Figma file. |

## Selection rule

Use at most one broad visual-direction or redesign system for a screen. Hallmark, Taste Skill, Unslop, and broad Impeccable redesign work occupy that role. The Vercel review rules and Playwright verification may complement the selected direction because they serve different roles.

### Setup commands for the optional MCP and skill sources

Register these only after the project approves the tool. Start a new session afterwards so the tools load.

```sh
# Figma MCP server (remote). Then run /mcp, select figma, and authenticate.
claude mcp add --scope user --transport http figma https://mcp.figma.com/mcp
codex mcp add figma --url https://mcp.figma.com/mcp

# Emil Kowalski's skills are vendored and installed by scripts/install.sh or install.ps1.
# Check for and pull upstream updates (review the diff before committing):
python scripts/vendor_skills.py --check
python scripts/vendor_skills.py --update
```

Figma also publishes a Claude Code plugin (`claude plugin install figma@claude-plugins-official`) that bundles the same server with Figma's own skills. Prefer the plain MCP registration unless those skills are wanted. Playwright MCP setup is in [`../BROWSER_TESTING.md`](../BROWSER_TESTING.md).

Before installing or copying from an external source, record its current commit or version, license and attribution, maintenance activity, relevant scripts or hooks, dependency and stack compatibility, accessibility assumptions, paid boundaries, and the exact files or commands adopted. Do not silently install any source listed here.
