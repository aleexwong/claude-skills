# silent-webfonts

CSS has no error channel for type. Ask for a weight that does not exist, an italic you
never loaded, or a family that failed to fetch, and the browser renders *something* —
close enough to survive review, wrong enough that the design is not what shipped.

Extracted from three consecutive bug-fix commits on one site, none of which were
visible to the type checker, the linter, or the production build.

## What it covers

- **`font-synthesis: none`** is the right setting and it changes the rules: no more
  faux-bold or faux-oblique, so every face you use must be in the font request.
- **The request is the contract.** Italics need the `1,…` half of the `ital` axis or
  every italic renders upright. A weight outside the family's range can return HTTP 400
  for the entire stylesheet, taking every family in that request down with it.
- **A bare `font-family: "X"` falls back to the browser default *serif*.** Name a stack;
  expose families as custom properties so no call site can skip it.
- **`tabular-nums` is a silent no-op** on a family with no `tnum` table — which is how
  a counter ends up jittering through digits in production.
- **Verify by measuring glyphs.** `document.fonts.check()` returned `true` for a weight
  that does not exist, an italic that was never loaded, and on a page that had failed to
  load entirely. The skill has the canvas-measurement calibration that does work.

## Install

```
/plugin marketplace add aleexwong/claude-skills
/plugin install silent-webfonts@alex-skills
```

Or copy `skills/silent-webfonts/` into your project's `.claude/skills/` directory.
