# Changelog

## 0.1.0
- Initial release, extracted from a production pSEO system (~80 configs, 5 clusters, prerendered and gated in CI)
- Page-as-data model with one accessor feeding routing, prerender, sitemap and schema — and the fallback-title drift trap
- Validation gate: per-page thresholds, cross-page similarity and cannibalization, link integrity and orphan detection, blockers vs warnings, non-zero exit
- Hub-and-spoke internal linking, schema generated from rendered fields, built-HTML verification, robots/sitemap agreement, intent-first cluster selection
