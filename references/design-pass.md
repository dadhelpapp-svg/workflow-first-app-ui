# Design pass

A user-facing build gets a real design pass: the look and every screen are decided before screen code is written, and the rendered result is checked against that look before the work counts as done. This stops apps from shipping with hand-written, one-off CSS that later needs a separate fix-up pass.

The pass has three parts: start from the shared look, plan each screen, and check the rendered screens.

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

New app-level CSS adds to the theme's tokens. It must not define a second palette, type scale, radius, or shadow set.

## 2. Plan every screen before screen code

The plan, spec, or handoff for user-facing work includes a design section written before implementation. For each screen or major state in scope, record:

| Item | What to write |
| --- | --- |
| Purpose | The user's job on this screen and its one primary action |
| Layout | Regions in order (shell, header, main, side panel), and what leads |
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
