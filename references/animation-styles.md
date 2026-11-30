# Animation style choice

Motion and illustration style is a product choice that belongs to the user. When it is open, ask instead of picking one silently.

## When to ask

Ask the user to choose an animation style before designing or generating motion work when both are true:

1. The task creates or restyles animated or illustrated visual content: a mascot or character, an animated illustration or Lottie file, hero, onboarding, loading, empty-state, or success art, or a new motion language for a product that has none.
2. No style is already set. Check project instructions, `DESIGN.md`, the project brief or spec, the established design system, and earlier decisions in the conversation first.

Do not ask when:

- the project already records an animation or illustration style, or the user named one in the request. Say which style you are following instead;
- the work is a bounded micro-interaction or transition polish inside an existing interface, such as a `review-animations`, `animation-performance`, or `remove-animations` pass from [Emil Kowalski's skills](tool-routing.md). Follow the existing motion language and tokens; or
- the task is a non-visual change, a fix, or a test that does not alter how motion looks.

## How to ask

Ask once, before producing assets or motion code, and keep working on parts of the task that do not depend on the answer.

- Use the host's structured choice tool when there is one (for example `AskUserQuestion` in Claude Code); otherwise post a short numbered list.
- Offer four to six options that fit the product, its audience, and its current visual language, drawn from the default list below or from a project-specific list. Recommend one and say why in a sentence.
- Always include "Follow the current look" when the product has a visual language, and "Something else" so the user can describe or reference their own style.
- Keep each option to a name and a short description of what it looks like and how it moves.

After the user chooses, record the style where later work will find it, such as the project's `DESIGN.md` or brief, so the question is not repeated. Treat the chosen style as a visual direction, not a reason to skip reduced-motion support, accessibility, performance budgets, or the component-selection order in [`../SKILL.md`](../SKILL.md).

## Default style list

This list is an editable starting point, not the only valid set. A project can replace or extend it in its own `DESIGN.md`, which then takes precedence.

| # | Style | Look and motion |
| --- | --- | --- |
| 1 | Soft clay 3D | Rounded, matte clay forms with soft shadows; squishy, bouncy easing. |
| 2 | Flat cartoon | Solid fills, simple shapes, bold outlines; snappy squash and stretch. |
| 3 | Blueprint | White line work on blueprint blue with grid and annotations; drawn-on strokes. |
| 4 | Riso print | Two or three overlapping spot inks with grain and slight misregistration; stepped, print-like frames. |
| 5 | 16-bit pixel | Limited palette and pixel grid; frame-by-frame sprite animation without smoothing. |
| 6 | Ink silhouette | High-contrast black shapes with brush texture; graceful, shadow-puppet movement. |
| 7 | Rubber hose | 1930s cartoon limbs that bend like hoses, pie-cut eyes; looping, bouncy cycles. |
| 8 | ASCII | Characters on a monospace grid; terminal-style redraws and typed reveals. |
| 9 | Cardboard cutout | Paper and cardboard layers with torn edges; stop-motion jitter and hinged joints. |
| 10 | 90s low poly | Faceted flat-shaded polygons; chunky rotations and early-3D camera moves. |

When adding a style, give it a name a user would recognize and one line on its look and motion. Do not copy a specific studio's, game's, or brand's characters or identity; describe the general style instead.
