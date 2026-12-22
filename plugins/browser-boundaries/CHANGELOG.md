# Changelog

## 0.1.0
- Initial release, extracted from a production client-heavy web app (metered map rendering, versioned security rules, account-optional tools)
- `metered-vendor-api` — one gateway module, per-kind pricing, cache/dedupe before budget, quantized keys, burst-and-sustained windows with a storage ladder, disposal and fallback rules, spend cap vs security boundary
- `client-trust-boundary` — authorization in rules not components, how rules shape client reads and writes, public vs proxied keys, redirect validation, honest client limits, headers, deletion, and a review checklist
- `guest-first-persistence` — validated and expiring local drafts, the pending-save handoff, client-minted ids for idempotent saves, merge semantics, foreign drafts on shared devices
