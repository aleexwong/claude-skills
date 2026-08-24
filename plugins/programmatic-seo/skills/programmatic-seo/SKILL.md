---
name: programmatic-seo
description: Ship a cluster of landing pages generated from config or data — comparisons, "free X alternative", per-city, per-distance, per-product — without producing the thin templated duplicates search engines discount. Covers the page-as-data model that routing, prerendering and the sitemap all read from one list, content variation, a CI validation gate (length thresholds, cross-page similarity, keyword cannibalization, orphans, broken links), hub-and-spoke internal linking, schema from the rendered fields, and the prerender check that catches a whole cluster falling back to the generic template. Use when asked for pSEO or landing pages at scale, when adding a page cluster or SEO config, when generating sitemaps or JSON-LD, and when templated pages are not ranking.
metadata:
  author: aleexwong
  version: "0.1.0"
---

# Landing pages at scale, without the spam

Programmatic SEO is cheap to build and easy to get discounted. The engineering is a day; the failure mode is not a broken page, it is eighty pages that a search engine reads as one page with a noun substituted, and quietly stops crawling.

So the system is three parts, and the third is the one people skip: **a page-as-data model**, **renderers that read it**, and **gates that refuse to ship a cluster that is thin, duplicated, orphaned, or cannibalizing itself**.

## 1. A page is a config object, not a component

```ts
export const calculatorSeoPages: SeoPageConfig[] = [
  {
    id: generatePageId('pace', 'marathon-pace-chart'),
    slug: 'marathon-pace-chart',
    path: '/calculator/marathon-pace-chart',
    title:  '…',      // < 60 chars
    description: '…', // < 160 chars
    h1: '…',
    intro: '…',
    bullets: ['…'],
    cta: { href: '/plan', label: '…' },
    faq: [{ question: '…', answer: '…' }],
    howTo: { … },     // optional
  },
];
```

Adding a page is appending an object. **Routing, prerendering, sitemap generation and schema all read that same array** through one exported accessor (`getAllSeoPaths()`), so a new page ships prerendered and indexed with no code touched. If adding a page requires editing a component, the system is not built yet — build it before the fifth page, not the fiftieth.

**The drift trap, which is silent and expensive:** if the router reads one list and the content model reads another, an entire cluster prerenders with the *fallback* title and body — same `<h1>`, same copy as the homepage, on eighty URLs — and nothing fails. Generate every consumer from one function. (See `source-of-truth`.)

## 2. Variation is content work, not string interpolation

Templates are fine as scaffolding. What cannot be templated is the part a reader would notice:

- Keep several title/description/intro forms per cluster and **select deterministically from the slug**, so the page is stable across builds and the cluster does not read as one sentence repeated.
- Interpolate real per-page facts — the distance, the elevation, the competitor's actual strengths — not just the name.
- **The honesty test:** if the only difference between two pages is a substituted noun, they are one page. Merge them, or write the difference.

For a comparison cluster specifically: name what the competitor genuinely does better (device sync, adaptive plans, coach tooling), because a page that pretends otherwise converts worse and ages badly. Keep claims durable — "subscription", "training-load metrics" — rather than prices and feature counts that go stale in a quarter and make every page wrong at once.

## 3. Gates, in CI, with an exit code

Validation is what separates this from spam. Score each page, then run the cross-page checks that a per-page validator cannot see.

Per page:

| Field | Min | Max | Why |
|---|---|---|---|
| title | 30 | 60 | truncation in results |
| description | 70 | 160 | truncation, and thinness below 70 |
| intro | 50 | — | thin-content signal |
| bullets | 2 | 6 | substance without padding |
| FAQ items | 2 | 10 | each answer ≥ 30 chars |

Across pages:

- **Similarity.** Jaccard word-overlap between every pair; anything above ~0.7 is a duplicate-content finding, not a warning to ignore.
- **Cannibalization.** Extract the primary keyword from each title and H1 and flag two pages competing for it. Two of your own pages splitting the same query is a self-inflicted ranking loss.
- **Duplicate paths**, missing required fields, and paths that fail `^/[a-z0-9\-/]+$`.
- **Link integrity:** every internal link resolves to a page in the set; every page is linked from at least one other (orphan detection).

Wrap it as one command that prints a report and exits non-zero — invalid pages, broken links, or a pile of duplicates fail the build. Distinguish **blockers** from **warnings**: missing required fields and duplicate paths block; a handful of thin pages warns, until thin pages exceed ~10% of the cluster, and then it blocks too. A gate nobody can run in one line is documentation.

## 4. Hub and spoke, generated

Flat page sets do not get crawled deeply. Give every cluster a hub — the tool's own landing page — and generate the rest:

- **Breadcrumbs** from the path, emitted as both UI and `BreadcrumbList` schema.
- **Related pages** by shared topics extracted from the content, scored, top N.
- **Siblings** under the same hub, and a couple of **cross-cluster** links (the pace page links the fuel page for the same race) so the clusters are not islands.
- **Sitemap priority derived from role** — hub, spoke, depth — rather than hand-typed per URL and drifting immediately.

Orphan detection in the gate is what keeps this honest; linking is easy to add and easy to forget for exactly the pages nobody visits.

## 5. Schema from the fields you already render

Generate `FAQPage`, `HowTo`, `BreadcrumbList`, `WebPage` from the same config fields the page displays. That is the whole rule: **never emit structured data for content that is not visible on the page** — it is a manual-action risk, and it happens the moment schema is authored separately from copy.

## 6. Prerender, then check the built HTML

A client-rendered landing page is an empty shell to most crawlers, which is the entire reason the cluster is not ranking. Prerender every path.

Then verify against the *build output*, not the dev server: for a sample from each cluster, assert the file exists **and** carries its own `<title>`, `<h1>`, description and canonical — not the fallback's. Count the pages: N configs should produce N prerendered files and N sitemap entries; a mismatch is the drift trap from §1.

## 7. The files around the pages have to agree

- **`robots.txt` and `sitemap.xml` must not contradict each other.** A path disallowed in robots and listed in the sitemap is a reported error in Search Console and is trivially machine-checkable.
- **One canonical host everywhere** — the canonical tag, the sitemap `loc`, any `Link` headers. Pick with or without `www` once.
- Regenerate the sitemap in the same command that builds, or as a checked step, so it cannot lag the page list.
- Above ~50k URLs, split into multiple sitemaps behind a sitemap index; stream the generation and chunk the page data rather than holding it all in memory.

## 8. Pick clusters by intent, not by volume

The cheapest wins are bottom-of-funnel, where the visitor is already comparing tools: "X vs Y", "free X alternative", "is X good for Z". They convert far better than the head term the whole industry is fighting over, and they are the pages you can honestly write. Give each page a CTA pointing at the *specific* tool that answers its query, not a generic signup.

Ship five, measure impressions and click-through per cluster in Search Console, and only then decide whether the cluster deserves fifty.

## What "done" reports

Numbers, not intentions:

```
79 configs across 5 clusters
79 sitemap entries added, 79 prerendered files, 0 fallback titles
validation: average score 94/100, 0 invalid pages
0 duplicate pairs above 0.7 similarity, 0 cannibalization conflicts
0 broken internal links, 0 orphans
```
