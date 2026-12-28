# Design pass

A user-facing build gets a real design pass: the look and every screen are decided before screen code is written, and the rendered result is checked against that look before the work counts as done. This stops apps from shipping with hand-written, one-off CSS that later needs a separate fix-up pass.

The pass has three parts: start from the shared look, plan each screen, and check the rendered screens. The agent chooses the look itself from the user's own house choices and common conventions for the kind of app, records why, and keeps going. The user does not have to pick each time; pickers are for when they want to choose or override.

A screen's design has three separate axes:

- **Theme:** colours, fonts, corner radius, and shadows. It changes how the screen looks, not where things are.
- **Layout:** the app shell every screen shares (sidebar, icon rail, inset sidebar, top navigation, sidebar with top bar, three columns) and each screen's page pattern (dashboard, data table, list and detail, board, calendar, settings form). It stays the same under any theme.
- **Component styles:** how each piece is drawn, chosen once for the whole app: buttons (solid, soft tint, outline, pill), cards (bordered, shadow, filled), tables (lined, striped, boxed grid), inputs, status badges, the active menu item, and density.

## 1. Start from the shared look

Pick the visual system before any component or screen code:

1. **Existing project.** Its implemented design system wins. Reuse its tokens, components, and shell. Do not import the shared look on top of it.
2. **New project, or a project with no design system.** Start from the user's shared look in the project brain: the trusted `theme` record with the `house-theme` capability.

   ```sh
   brain="python <skill-folder>/scripts/project_brain.py"
   $brain search "house theme" --type theme --capability house-theme --full
   $brain assets <theme-id>       # the stylesheet and config files to copy
   ```

   Copy its stored files into the project (for example `src/app/globals.css` and the Tailwind theme), load its fonts, and build on its tokens. Map any component library onto those tokens (shadcn/ui reads `--background`, `--primary`, and the rest) rather than keeping the library's default palette.
3. **No trusted theme record.** Choose a theme that suits the app (see the defaults below), say which and why in the plan, and continue. Do not silently fall back to framework defaults or blank CSS.

### Choose the layout and component styles without waiting

Choose all three axes yourself, in this order, and write each choice and a one-line reason in the plan:

1. The project's implemented design system, where it has one.
2. The user's house records in the project brain: the `house-theme` theme, and any trusted records for house layout or component styles (`search "house" --type theme` or `--type component`).
3. The conventions below for the kind of app or screen. These follow how well-regarded products in each category are built, not what a generator produces by default.

| Kind of app | App shell | Notes |
| --- | --- | --- |
| Work app with 5+ sections (CRM, admin, back office, clinic, inventory) | Sidebar + top bar (shadcn/ui `sidebar-16`) | Search and account in the top bar |
| Small tool with up to 5 sections | Top navigation | Content centred, max about 1200 px |
| Dense data or board-heavy tool | Icon rail (`sidebar-07`) | Gives tables and boards the width |
| Inbox, messages, tickets with saved views | Three columns (`sidebar-09`) | Views or folders in the middle column |
| Customer-facing booking or portal | Top navigation, phone first | Large primary action, few choices per screen |
| Marketing site or landing page | Header, full-width sections, footer | Not an app shell; follow `design-guide.md` and the content |

| The user's job on the screen | Page pattern |
| --- | --- |
| See what needs attention today | Dashboard of exceptions and next actions, not a wall of metrics |
| Scan, sort, and bulk-act on records | Data table with search, filters, and paging |
| Work through records one at a time | List + detail |
| Move work through stages | Board |
| Book or schedule | Calendar (week on desktop, agenda on phone) |
| Change settings or fill a long form | Settings form in labelled sections |

Component styles, unless a house record says otherwise: solid primary button with outline secondary, bordered cards without decorative shadows, lined table rows, outlined inputs, soft-tint status badges with text, tinted active menu item, normal density (compact for data-heavy tools). Build them as variants in the project's own component files (for example a `soft` Button variant), not as one-off classes on screens.

Record the choices in the plan: the theme (brain record id, or source and preset name), the app shell (with its source block), each screen's page pattern, and the component styles.

### Pickers, when the user wants to choose

Show the pickers only when the user asks to choose, asks for a different look, or the app is a new kind of product with no house look and no clear convention. Otherwise do not wait on them.

- [Theme picker](https://claude.ai/artifact/MwM5AbNH8KbUczV4zXGhVL): 60 free tweakcn and daisyUI themes on a sample work-app screen, with Copy CSS.
- [Layout picker](https://claude.ai/artifact/Masn11Kb8PTUmf2W68SHsT): six app shells and six page patterns, desktop and phone width.
- [Component style picker](https://claude.ai/artifact/YXGCUGSGnxAKEydRm3udTS): variants for buttons, cards, tables, inputs, badges, menu items, and density, with the shadcn/ui variant for each.

When the agent can't reach these links, or the sample screen would mislead for this domain, build a similar picker on a screen from this app's own workflow. When the user settles on a choice that should apply to future apps, propose it as a project brain candidate (for example a `house` layout or component-style record); promoting it needs the user's explicit approval. A pick from an outside source goes in only after its licence is checked.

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
| Layout | The chosen app shell and this screen's page pattern, then regions in order (shell, header, main, side panel), and what leads |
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

Save the screenshots as PNG or JPEG in `.design-check/` at the repository root, with a `.gitignore` containing `*` in that folder so they are not committed.

**Finish check (Claude Code plugin only).** When the skill is installed as a plugin, a hook compares the repository with its state at the start of the session. If screen files changed (`.tsx`, `.jsx`, `.vue`, `.svelte`, `.astro`, `.html`, or stylesheets) and there is no desktop and phone screenshot newer than the last change in `.design-check/` or `.playwright-mcp/`, Claude is sent back once. It does not repeat for the same changes. The check sees only file times and image sizes. It cannot tell whether every screen was captured or whether the result looks right, so the comparison above is still the agent's job.

### Remove the AI-default look

Review every new or changed screen and state, not only the main page: navigation, empty, loading, error, and permission states, dialogs, toasts, forms and their validation, tables at their longest and emptiest, login and sign-up, 404 and error pages, page titles and favicon, and the footer of a site. Remove each of these unless the brief or the house look asks for it:

- framework or library defaults left as they came (stock shadcn zinc, default blue links, system fonts, unstyled scrollbars and focus rings);
- purple or indigo gradients, gradient text, glows, and glassmorphism used as decoration;
- the generic page: a centred hero with a vague headline, three icon-in-circle feature cards, and a call to action;
- a wall of identical stat cards that don't lead to records, and charts with made-up or meaningless data;
- every block in a rounded card with a shadow, cards inside cards, and the same large radius on everything;
- emoji used as icons, mixed icon sets, and icons that add nothing to a label;
- everything centred, with the same spacing everywhere and no clear primary action;
- placeholder or filler copy ("Welcome to your dashboard", "Lorem ipsum", "Get started today"), and labels that name the system rather than the user's task;
- badges, pills, and colour used for decoration rather than status.

Write the real content and data the user will see, use the house tokens for every colour, and give each screen one obvious next action. When a broad redesign tool such as Unslop or Impeccable is approved for the project (see [`tool-routing.md`](tool-routing.md)), its audit can add evidence here.

Fix mismatches and AI-default patterns, and capture again. In the report, attach or link the final screenshots, name the screens and sizes checked, and list any mismatch left on purpose with its reason. Screenshots are evidence for review. They do not replace the keyboard, focus, console, and failed-request checks in [`verification.md`](verification.md), or the application's tests.

If the app cannot be rendered (no runnable baseline, missing credentials, or no browser), report the design check as not done. Do not mark the UI task complete.
