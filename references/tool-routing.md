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
| [Open Higgsfield skills](https://github.com/mojomast/open-higgsfield-skills) | Conditional free asset generator; adopt `flux3-klein-stills`, `image-edit`, and `background-matte` only | Bespoke interface imagery once a screen's layout and content are settled: `flux3-klein-stills` for hero, empty-state, onboarding, and illustration images; `image-edit` to adjust, reframe, or outpaint one of them to a new aspect; `background-matte` to cut a subject out to a transparent or solid background | MIT skills, reviewed at commit `5a1a2d4` (early, community-built; most workflows checked statically, not run end to end). Free and open weights, but each job runs on a ComfyUI server the user provides: a local GPU (about 12 GB for stills, 16 to 20 GB for edits, 2 to 4 GB for mattes, all estimates) or a Google Colab tunnel. The user downloads the weights; set `COMFY_URL` and run the skill's `preflight.py` before the first job. Weight licenses are the project's to confirm on each model card before commercial use: FLUX.2 Klein 9B is non-commercial and FLUX 3 Klein is unverified, so prefer FLUX.2 Klein 4B (Apache-2.0, unverified) for shipped assets. Generated assets are content, not interface structure: never use them in place of real data, text, icons from the project's set, or accessible markup, and give each image alt text. Not adopted: `video-director` and the other 33 skills, which make video, audio, and film assembly outside this skill's scope. |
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

### Setup commands for Open Higgsfield skills

Install only the three adopted skills, after the project approves a ComfyUI server and the model weights. Each skill folder bundles its own standard-library Python client, so no other skill from the pack is needed.

```sh
git clone --depth 1 https://github.com/mojomast/open-higgsfield-skills
cd open-higgsfield-skills

# Claude Code
mkdir -p ~/.claude/skills
cp -r skills/flux3-klein-stills skills/image-edit skills/background-matte ~/.claude/skills/

# Codex (reads ~/.agents/skills)
mkdir -p ~/.agents/skills
cp -r skills/flux3-klein-stills skills/image-edit skills/background-matte ~/.agents/skills/

# Point the skills at your ComfyUI server (local or a Google Colab tunnel)
export COMFY_URL=http://127.0.0.1:8188
```

Start a new session so the skills load. Each skill's `references/requirements.md` lists the ComfyUI node packs and weight files it needs; agents must not download weights or start paid Colab compute without the user's approval.

Before installing or copying from an external source, record its current commit or version, license and attribution, maintenance activity, relevant scripts or hooks, dependency and stack compatibility, accessibility assumptions, paid boundaries, and the exact files or commands adopted. Do not silently install any source listed here.
