---
name: silent-webfonts
description: Ship webfonts that actually render the faces you designed with — because a face you did not request is not an error, it is a fallback that looks almost right. Covers font-synthesis and what it changes, getting every weight and the italic axis into the font request, fallback stacks (a bare family name falls back to serif), tabular figures needing a tnum table in the family, and how to verify what loaded by measuring glyph metrics rather than trusting document.fonts.check(). Use when adding or changing a webfont or font URL, when a heading renders lighter than specified, when italics come out upright, when digits jitter in a counter or a column of numbers, when setting font-synthesis or font-variant-numeric, and when verifying a typography change.
metadata:
  author: aleexwong
  version: "0.1.0"
---

# Webfonts fail silently

CSS has no error channel for type. Ask for a weight that does not exist, an italic you never loaded, or a family that failed to fetch, and the browser renders *something* — close enough that it survives review, wrong enough that the design is not what shipped. There is no console warning, no failed request in the tab you are looking at, and no test that fails.

Three changes make this manageable: declare the constraint, put every face in the request, and verify by measuring glyphs.

## 1. `font-synthesis: none` — right, and it changes the rules

```css
:root { font-synthesis: none; }
```

Without it, the browser fakes what it lacks: smeared faux-bold, sheared faux-oblique. With it, you get the real face or you get the nearest one you did load. That is the correct trade — but it converts a cosmetic problem into a silent one, and every rule below follows from it. **Any face missing from the font request now renders as something else, with no error anywhere.**

Write that consequence in the project's own notes, not just the CSS. "We set `font-synthesis: none`" is a setting. "A weight missing from the URL renders as the nearest one you did request, silently" is the memory that saves the next person a bug.

## 2. The request is the contract

```html
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,400..700;1,9..40,400..700&family=Space+Grotesk:wght@400..700&display=swap" rel="stylesheet" />
```

Every axis you use in markup has to be in that URL:

- **Italics need the `1,…` half of the `ital` axis.** Drop it and every `italic` element on the site renders upright. Nothing fails; the page just quietly stops having italics.
- **Weights are bounded by the family, not by your utility classes.** A display family that stops at 700 makes `font-extrabold` and `font-black` render as 700 — and requesting `wght@800` from Google Fonts returns **HTTP 400 for the whole stylesheet**, so a single out-of-range weight can take down every family in that request. Check the family's real range before adding a class, and pick a heavier family if the design needs 800.
- **A variable-font range (`400..700`) covers the weights inside it**; a static list (`400;700`) does not cover 500. Know which one you asked for.
- Keep it to one request with `display=swap`, and preconnect to both hosts — the font files come from a different origin than the stylesheet, and that one needs `crossorigin`.

Adding a weight or style to markup is not enough. If it is not in the URL, it did not ship.

## 3. Fallback stacks are not optional

```css
/* wrong: falls back to the browser default *serif* if the font fails */
font-family: "Space Grotesk";

/* right */
font-family: "Space Grotesk", system-ui, sans-serif;
```

A bare family name is a design that turns into Times New Roman on a slow network, a blocked CDN, or a corporate proxy — the review environment where a screenshot is least likely to be taken. Expose the families once as custom properties (`--display`, `--body`, `--mono`) and use those everywhere, so no call site can name a bare family by hand.

## 4. Tabular figures depend on the family, not on the declaration

`font-variant-numeric: tabular-nums` only does something if the family ships a `tnum` table. On a family without one it is a **silent no-op** — the declaration is there, the review passes, and the digits still jitter.

Anything that animates through numbers (a counter, a live pace, a timer) or stacks them in a column (a results table, a price grid) has to use a family you have verified has `tnum`, or be given a fallback. It is common for a display face to have the table and a body face not to — which means the constraint runs the opposite direction from the usual "headings in display, everything else in body".

## 5. Verify by measuring glyphs

Reading the CSS proves nothing, and the obvious API lies:

**`document.fonts.check()` is not a probe.** It reports whether a string *can be rendered*, and a fallback counts as yes. It returned `true` for a weight the family does not have, for an italic that was never loaded, and kept returning `true` on a page that had failed to load entirely.

Measure instead, calibrated against deliberate nonsense:

```js
const m = (font, text = "Handgloves 2:06") => {
  const c = document.createElement("canvas").getContext("2d");
  c.font = font;
  return c.measureText(text).width;
};

// A family that is not applied measures identically to one that does not exist.
const isFallback   = Math.abs(m("400 40px 'DM Sans'") - m("400 40px 'NoSuchFontXYZ'")) < 0.01;
// A weight that was not loaded measures identically to the one it fell back to.
const boldIsFake   = Math.abs(m("800 40px 'Space Grotesk'") - m("700 40px 'Space Grotesk'")) < 0.01;
// An italic that is not real measures identically to its upright.
const italicIsFake = Math.abs(m("italic 400 40px 'DM Sans'") - m("400 40px 'DM Sans'")) < 0.01;
```

And two checks around the measurement itself:

- **`[...document.fonts]` empty means nothing loaded** — every conclusion you are about to draw is about the fallback stack, not your design. Assert it before judging anything.
- **Print the element's text next to its computed styles.** A run of plausible-looking font metrics once described a proxy error page rendering `"…this proxy only accepts…"` in Times New Roman. Without the content beside the numbers, that reads as a real finding about the app.

For tabular figures, measure two digit strings of equal length with the feature on: `"1111111111"` and `"0888888888"` must come out the same width, or the family has no `tnum` table.

Drive this in a real browser at more than one viewport. A font bug is invisible to the type checker, the linter, and the production build — every one of these was caught in a screenshot or a measurement, and none of them in source.

## 6. Write the constraints down at the point of use

The durable artifact from a font session is a short list of consequences, kept with the project:

> Space Grotesk stops at 700 — `font-extrabold` on a heading silently renders 700; use `font-bold` or switch families.
> Italics need the `1,…` axis on the DM Sans request; drop it and every italic renders upright.
> Space Grotesk has `tnum`, DM Sans does not — any column of numbers or animated counter uses the display family.
> Never name a bare family; use `--display` / `--body`.

That list is worth more than the fix that produced it: the fix is done, the constraint is permanent, and the next person to write `font-extrabold` will not otherwise know.
