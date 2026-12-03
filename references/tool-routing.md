# Design and verification tool routing

Use external tools by role. Do not install several broad visual-direction systems and let them compete over the same interface. Project instructions and an implemented design system remain authoritative.

Last reviewed: 2026-12-03. Repository activity, stars, licenses, pricing, and install behavior can change; verify them again before adoption.

| Source | Decision | Appropriate role | Important boundary |
| --- | --- | --- | --- |
| [Vercel Web Design Guidelines](https://github.com/vercel-labs/agent-skills) | Core, conditional | Code-level web UI, accessibility, and usability review when that audit is in scope | Review guidance, not a generative design system or a substitute for rendered testing. Use the installed copy and refresh its current rules as its own instructions require. |
| [Modern Web Guidance](https://github.com/GoogleChrome/modern-web-guidance) | Recommended conditional platform reference | Look up the current native HTML, CSS, and client-side JavaScript approach (dialogs, popovers, container queries, view transitions, forms, Core Web Vitals, passkeys, and similar) before writing ad-hoc code or adding a dependency | Apache-2.0, from Google Chrome with Edge, Firefox, and MDN. Installed as a plugin, not vendored: the skill runs `npx -y modern-web-guidance@latest`, so it needs Node.js 22+ and network access on first use, and its guides update with the package. The CLI sends anonymous telemetry (search queries, guide IDs, agent name); set `DISABLE_TELEMETRY=1` to opt out. It is a platform reference, not a design system: project components, tokens, browser-support policy, and business rules stay authoritative. Skip it for backend, infrastructure, and tooling work. |
| [Playwright MCP](https://github.com/microsoft/playwright-mcp) | Core verification | Exercise real workflows, responsive viewports, keyboard behavior, console output, requests, and screenshots | Browser evidence complements unit, domain, schema, contract, type, and build checks; it does not replace them. |
| [Impeccable](https://github.com/pbakaus/impeccable) | Preferred optional audit and polish tool | Narrow critique, audit, polish, and detector passes on an existing interface | Pin or record the version and review installers, hooks, telemetry, and automation behavior. Do not use live-edit mode on a deployed site or bypass normal safeguards. |
| [Awesome Design MD](https://github.com/VoltAgent/awesome-design-md) | Optional reference library | Compare documented visual systems and derive a project-owned `DESIGN.md` | Treat brand files as references. Do not blindly copy another company's identity, trademarks, or product-specific rules. |
| [Unslop](https://github.com/heydamir/unslop) | Explicit-use redesign aid | Structured diagnosis and redesign of an existing generic-looking interface | Its CC BY 4.0 license requires attribution. It overlaps broad redesign tools, so select it deliberately instead of stacking it with Hallmark, Taste Skill, or an Impeccable redesign pass. |
| [Taste Skill](https://github.com/Leonxlnx/taste-skill) | Optional visual-direction system | Greenfield marketing or company sites that need an explicitly chosen art direction | Broad scope, hooks, runtime requirements, and a large asset surface make it unsuitable as a silent global default. Review and pin before installation. |
| [Transitions](https://github.com/Jakubantalik/transitions.dev) | Conditional motion specialist | A project that specifically needs transition design or bounded motion recipes | Honor reduced motion. Verify the free/Pro boundary and redistribution terms. Hosted source-fix services require explicit approval and a privacy review. |
| [Higgsfield skills](https://github.com/higgsfield-ai/skills) | Conditional asset generator; adopt `higgsfield-generate` and `higgsfield-brandkit` only | `higgsfield-generate` for bespoke interface imagery (hero, empty-state, onboarding, and illustration assets, plus SVG or GIF output) once the screen's layout and content are settled. `higgsfield-brandkit` when a project has no brand yet and needs a palette, logo mark, and typography to turn into design tokens | MIT, reviewed at v0.14.0 (commit `2700040`). Installed per agent, not vendored, because every job calls the hosted Higgsfield CLI and spends account credits. It needs `higgsfield auth login`; check `higgsfield generate cost` before large batches. Generated assets are content, not interface structure: never use them in place of real data, text, icons from the project's set, or accessible markup, and give each image alt text. Brandkit output feeds the project's tokens and `DESIGN.md`; it does not override an existing design system or supplied brand assets. Brandkit may ask to install local tools (Playwright Chromium, ImageMagick, LibreOffice, and others) for full exports. Not adopted: `higgsfield-websites` (builds and deploys on Higgsfield's own React and Cloudflare stack, which conflicts with project stack choice and existing-system research), and the product-photoshoot, marketplace-cards, soul-id, faceless-video, video-explainer, and youtube-thumbnail skills (marketing and video work outside this skill's scope). |
| [BoardUI](https://github.com/BoardUI/boardui) | Conditional baseline or component donor | New Next.js and Tailwind v4 dashboards or agentic interfaces whose stack matches | It is a UI library with free and paid surfaces, not universal project authority. Verify the exact item and do not introduce a second component system into an established application. |

## Selection rule

Use at most one broad visual-direction or redesign system for a screen. Hallmark, Taste Skill, Unslop, and broad Impeccable redesign work occupy that role. The Vercel review rules and Playwright verification may complement the selected direction because they serve different roles.

### Setup commands for Modern Web Guidance

Install it once per agent after the project approves it, then start a new session so the skill loads. Use the `googlechrome` marketplace; the copy in `claude-plugins-official` no longer receives updates.

```sh
# Claude Code (run inside a session), then open /plugin and enable auto-update for the googlechrome marketplace
/plugin marketplace add GoogleChrome/modern-web-guidance
/plugin install modern-web-guidance@googlechrome

# Codex
codex plugin marketplace add GoogleChrome/modern-web-guidance
codex plugin add modern-web-guidance@googlechrome

# Optional: opt out of the CLI's anonymous telemetry (add to your shell profile)
export DISABLE_TELEMETRY=1
```

The plugin also ships a `chrome-extensions` skill; it only activates for browser-extension work. If a project has a browser-support policy, record it in the project's `AGENTS.md` so the skill's fallback advice follows it.

### Setup commands for Higgsfield skills

Install only the two adopted skills, once per agent, after the project approves Higgsfield use and spend. The Claude Code plugin marketplace installs all nine skills, so prefer `npx skills` with explicit skill names.

```sh
# Higgsfield CLI (review the script first), then sign in interactively
curl -fsSL https://raw.githubusercontent.com/higgsfield-ai/cli/main/install.sh | sh
higgsfield auth login

# Claude Code and Codex
npx skills@latest add higgsfield-ai/skills -g -a claude-code codex --skill higgsfield-generate --skill higgsfield-brandkit
```

Start a new session so the skills load. Agents must not run `higgsfield auth login` for the user, and should confirm the expected credit cost before a large or video generation batch.

Before installing or copying from an external source, record its current commit or version, license and attribution, maintenance activity, relevant scripts or hooks, dependency and stack compatibility, accessibility assumptions, paid boundaries, and the exact files or commands adopted. Do not silently install any source listed here.
