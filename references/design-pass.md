# Design pass

A user-facing build gets a real design pass: the look and every screen are decided before screen code is written, and the rendered result is checked against that look before the work counts as done. This stops apps from shipping with hand-written, one-off CSS that later needs a separate fix-up pass.

The pass has three parts: start from the shared look, plan each screen, and check the rendered screens. During planning, the user picks the look and the layout from visual pickers before any screen code is written.

A screen's design has three separate axes:

- **Theme:** colours, fonts, corner radius, and shadows. It changes how the screen looks, not where things are.
- **Layout:** the app shell every screen shares (sidebar, icon rail, inset sidebar, top navigation, sidebar with top bar, three columns) and each screen's page pattern (dashboard, data table, list and detail, board, calendar, settings form). It stays the same under any theme.
- **Component styles:** how each piece is drawn, chosen once for the whole app: buttons (solid, soft tint, outline, pill), cards (bordered, shadow, filled), tables (lined, striped, boxed grid), inputs, status badges, the active menu item, and density.

## 1. Start from the shared look

Pick the visual system before any component or screen code:

1. **Existing project.** Its implemented design system wins. Reuse its tokens, components, and shell. Do not import the shared look on top of it.
2. **New project, or a project with no design system.** Start from the user's shared look in the project brain: the trusted `theme` record with the `house-theme` capability.

   ```sh
   brain="python ~/.claude/skills/workflow-first-app-ui/scripts/project_brain.py"
   $brain search "house theme" --type theme --capability house-theme --full
   $brain assets <theme-id>       # the stylesheet and config files to copy
   ```

   Copy its stored files into the project (for example `src/app/globals.css` and the Tailwind theme), load its fonts, and build on its tokens. Map any component library onto those tokens (shadcn/ui reads `--background`, `--primary`, and the rest) rather than keeping the library's default palette.
3. **No trusted theme record, or the user asks for a different look.** Say so in the plan, and ask the user which look to use before writing screen code. Do not silently fall back to framework defaults or blank CSS.

### Show the user the pickers

For a new app, a new screen family, or a redesign, show the user a theme picker, a layout picker, and a component style picker during planning and wait for their picks before screen code. Skip this only when the project's implemented design system already fixes both, or the user says to skip it.

- **Theme picker:** the user's existing [theme picker](https://claude.ai/artifact/MwM5AbNH8KbUczV4zXGhVL) (60 free tweakcn and daisyUI themes on a sample work-app screen, with Copy CSS). Offer the house theme first when one exists.
- **Layout picker:** the user's existing [layout picker](https://claude.ai/artifact/Masn11Kb8PTUmf2W68SHsT) (six app shells and six page patterns on one sample screen, desktop and phone width, with Copy choice).
- **Component style picker:** the user's existing [component style picker](https://claude.ai/artifact/YXGCUGSGnxAKEydRm3udTS) (variants for buttons, cards, tables, inputs, badges, menu items, and density on one sample screen, with Copy choice that names the shadcn/ui variant for each).

Share the links when the agent can reach the user's artifacts. Otherwise, or when the app's domain differs enough that the sample screen would mislead, build a similar picker page that renders the candidate themes or layouts on a screen from this app's own workflow, using its real entities and primary action, and share it. A picker shows choices; it is not a design to copy pixel for pixel.

Record the picks in the plan: the theme (brain record id, or source and preset name), the app shell (with its source block, for example shadcn/ui `sidebar-16`), each screen's page pattern, and the component styles. Build the picked styles as variants in the project's own component files (for example a `soft` Button variant), not as one-off classes on screens. A pick from an outside source goes into the project brain only as a candidate, and only after its licence is checked; promoting it needs the user's explicit approval.

Free layout sources, reviewed 2026-12-19 (verify each item's licence before reuse):

| Source | Licence | Use |
| --- | --- | --- |
| [shadcn/ui blocks](https://ui.shadcn.com/blocks) | MIT | Sidebar shells `sidebar-01` to `sidebar-16`, `dashboard-01`, login and signup. `npx shadcn@latest add <block>` |
| [Preline application UI](https://preline.co/blocks/application-ui/) | MIT plus Preline fair-use terms; Pro is paid | Shells, tables, forms, settings pages to port into the project's components |
| [HyperUI](https://hyperui.dev) | MIT | Side menus, stats, tabs, charts (parts, not whole layouts) |
| [shadcnblocks.com](https://www.shadcnblocks.com) | Mixed free and paid | Ideas; store only free items after checking each |
| [Tailwind Plus application UI](https://tailwindcss.com/plus/ui-blocks) | Paid, no redistribution | Reference only |

New app-level CSS adds to the theme's tokens. It must not define a second palette, type scale, radius, or shadow set.

## 2. Plan every screen before screen code

The plan, spec, or handoff for user-facing work includes a design section written before implementation. For each screen or major state in scope, record:

| Item | What to write |
| --- | --- |
| Purpose | The user's job on this screen and its one primary action |
| Layout | The picked app shell and this screen's page pattern, then regions in order (shell, header, main, side panel), and what leads |
| Components | Each component and where it comes from: project component, brain record id (`recall` or `search --type component`), library item, or new original component with the reason |
| Content and data | The records, fields, and counts shown, and where each comes from |
| States | Loading, empty, error, permission-limited, success, and recovery, where reachable |
| Phone layout | What collapses, what moves, and how the primary action stays reachable at phone width |

Recall from the brain before choosing components, and prefer a trusted record over writing a new component. List any brain record you rejected and why. Keep the plan short: a table or a few lines per screen is enough. When the project uses Spec Kit, put this section in the feature's `plan.md`.

## 3. Check the rendered screens before calling UI work done

UI work is not done until every new or changed screen has been rendered and checked at two sizes:

- **Desktop:** 1440 × 900.
- **Phone:** 390 × 844.

Use the configured Playwright MCP server or Playwright scripts (see [`../BROWSER_TESTING.md`](../BROWSER_TESTING.md)). For each screen and size, take a full-page screenshot and compare it against the shared look (or the existing app's own screens):

- surfaces, primary and accent colors, and sidebar match the theme tokens;
- headings, body text, and numbers use the theme's fonts and weights;
- spacing, radius, shadows, buttons, inputs, and tables match the theme's components;
- no default browser or library styling shows through (unstyled buttons, default blue links, system fonts);
- no horizontal page overflow at phone width, and the primary action is reachable; and
- the planned states render as designed.

Fix mismatches and capture again. In the report, attach or link the final screenshots, name the screens and sizes checked, and list any mismatch left on purpose with its reason. Screenshots are evidence for review. They do not replace the keyboard, focus, console, and failed-request checks in [`verification.md`](verification.md), or the application's tests.

If the app cannot be rendered (no runnable baseline, missing credentials, or no browser), report the design check as not done. Do not mark the UI task complete.
