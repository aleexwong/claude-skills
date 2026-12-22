# programmatic-seo

Programmatic SEO is a day of engineering and a long tail of ways to get discounted.
The failure mode is not a broken page — it is eighty pages a search engine reads as
one page with a noun substituted.

Extracted from a live pSEO system: roughly eighty configs across five clusters, all
prerendered, all in the sitemap, with a validation gate that fails the build.

## What it covers

- **A page is a config object.** Routing, prerendering, sitemap and schema all read one
  array through one accessor, so adding a page touches no code. Including the silent
  drift trap: when the router reads one list and the content model reads another, a
  whole cluster prerenders the generic fallback and nothing fails.
- **Variation that is content work, not interpolation** — deterministic per-slug
  selection, real per-page facts, and the honesty test for whether two pages are one.
- **Gates that run in CI with an exit code** — length thresholds, Jaccard similarity
  across every pair, keyword cannibalization between your own pages, duplicate paths,
  broken internal links, orphan detection; blockers separated from warnings.
- **Hub and spoke, generated** — breadcrumbs, related pages, siblings, cross-cluster
  links, sitemap priority derived from role rather than hand-typed.
- **Schema from the fields you already render**, never for content that is not visible.
- **Checking the built HTML**, not the dev server: N configs must produce N prerendered
  files with their own titles, and N sitemap entries.
- **Picking clusters by intent** — bottom-of-funnel comparison and "free alternative"
  queries over the head term everyone is fighting for.

Pairs with [`agent-legible`](../agent-legible), which handles the other reader: the
same pages, fetched as Markdown by an agent rather than crawled as HTML.

## Install

```
/plugin marketplace add aleexwong/claude-skills
/plugin install programmatic-seo@alex-skills
```

Or copy `skills/programmatic-seo/` into your project's `.claude/skills/` directory.
