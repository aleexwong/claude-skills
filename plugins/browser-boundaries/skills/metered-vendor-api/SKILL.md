---
name: metered-vendor-api
description: Call a metered third-party API from the browser without letting the client run up the bill — one gateway module, the cheap primitive by default, a persistent cache and in-flight dedupe ahead of any spend, a rolling burst-and-sustained budget, and a zero-network fallback that still shows something. Use when a vendor bills per request, per map load, per token or per lookup and the call happens client-side; when a public key ships in the bundle; when adding a maps, geocoding, media or AI SDK to a frontend; when a bill spikes or a reload costs money; and when writing or reviewing client-side caching, deduping or rate limiting.
metadata:
  author: aleexwong
  version: "0.1.0"
---

# Spending money from the browser

A metered vendor key that ships in the bundle turns every component mount into a purchase, and the browser is the one environment where you control neither how often the code runs nor who runs it. A visitor holding down F5 is a billing event loop. Nothing in the stack will tell you: the feature looks identical whether it costs one request or two hundred.

Everything below is one property — **a call must be the last resort, not the first move** — worked out at each layer.

## 1. One gateway module, or none of this is real

Put every call to the vendor behind a single directory, and say so where people will read it:

> All Mapbox access goes through `src/lib/mapbox/`. Do not call `api.mapbox.com` or construct a `mapboxgl.Map` outside it — usage that skips this module is unmetered, and nothing will tell you it is happening.

Then **grep for counter-examples before you write that sentence down.** A codebase shipped exactly that invariant into its contributor docs while a stray `utils/geocoding.ts` was still calling the vendor host directly, on every poster open. An invariant in a doc is a claim about the whole repo; verify it or scope it.

## 2. Price the kinds separately, and default to the cheap one

Vendors rarely have one price. Name each kind of request in config, with what it costs:

| Kind | What it is | Vendor charges |
|---|---|---|
| `static-image` | one rendered PNG from an images endpoint | one API request |
| `gl-session` | a live interactive map | one **map load** — the expensive unit |
| `geocoding` | one reverse lookup | one lookup |

Then make the cheap primitive the default and the expensive one opt-in for the interaction that genuinely needs it. A static image is a plain `<img>`: it re-renders free, survives prerendering, and gets real alt text. Reach for the live map only when the thing must pan, zoom, or track a cursor.

## 3. Fixed order of operations on every call

```
1. persistent cache hit        -> render, zero requests
2. request already in flight   -> join it, zero requests
3. budget check                -> denied? hand the caller a reason
4. fetch -> cache -> render
```

Two details decide whether this works:

- **Cache before budget.** A cached render must never be refused; the budget exists to stop new spend, not to make a free render fail.
- **Register the in-flight promise synchronously.** Nothing may `await` between the "is one in flight?" check and the call that registers it, or two components mounting in the same tick both miss and both buy. Write that constraint in a comment next to the check — it is invisible to a reviewer and one refactor away from breaking.

## 4. Make the cache key stable on purpose

A cache whose key moves is a cache that never hits.

- **Strip the credential from the key.** The token rotates; the image does not.
- **Quantize measured inputs.** A container measured at 741px and then 738px is one image. Rounding dimensions to 40px buckets means a scrollbar appearing or a window nudge reuses the cached bytes instead of buying a differently-sized copy.
- **Keep the bytes yourself,** in IndexedDB with a TTL and LRU eviction on both entry count and total bytes. This is deliberately not the HTTP cache: a hard refresh bypasses that one, and a service worker makes its behaviour hard to reason about.
- **Degrade to an in-memory map** when IndexedDB is unavailable (private browsing, prerender) — and give that tier its own eviction, because in those contexts it is the only cache there is.

Measured after this: 13 consecutive loads of one page make **one** vendor request; the other 12 are served locally.

### The geometry that arrives late

The subtlest doubling: a page renders with bundled placeholder data, then swaps in the fuller record from the database. The fingerprint changes, the second render misses the cache, and every page view costs two images instead of one.

Give the hook an `awaitingPoints`-style flag and hold the request until the input settles, covering the wait with the free fallback. **Measure cost on the real render sequence, not on first paint** — this one was invisible in every screenshot and only showed up in a request count.

## 5. The budget: two windows, and honesty about what it holds

A rolling log of request timestamps per kind, with two windows that must both pass:

| Kind | Burst | Sustained |
|---|---|---|
| `static-image` | 12 / 30s | 120 / hour |
| `gl-session` | 4 / 30s | 40 / hour |
| `geocoding` | 6 / 30s | 60 / hour |

Set them well above ordinary use — a visitor reading three pages and opening one live map spends 3 and 1 — so the cap only ever catches abuse and loops.

- **A denied caller is not logged.** Being refused must never push your own retry further away.
- **Storage ladder: `localStorage` → `sessionStorage` → memory, first writable wins.** Try session storage on its own: browsers that block local storage in private mode do not always block both, and anything surviving a reload keeps the cap meaningful against the case it exists for.
- **Latch the fallback on the first write failure.** If reads keep coming from Web Storage while writes go to memory, every recorded request is silently dropped and the cap stops applying — the one failure mode this module must not have.

Then **run the degraded path before you describe it.** A doc claimed the cap "still applies" in memory-only mode, calling it per-tab. Module state dies with the page, so it is per *page load*; across 15 navigations the cap did not hold at all. That claim survived review and only fell over when someone actually blocked storage in a browser:

| Storage | Requests over 15 routes | Cap holds |
|---|---|---|
| `localStorage` | 12 | yes |
| local blocked, session writable | 12 | yes |
| both blocked | 15 | **no** |

Publish the table, then say precisely what is and is not covered: reloading one route is still free (the image cache serves it with no request at all — 12 reloads, 0 requests, measured with storage blocked); rapid navigation across many distinct routes is uncapped in that mode, and that is accepted.

## 6. Charge at creation, and dispose of what keeps spending

- **Spend the budget when the resource is actually constructed,** not at the top of the effect. Strict-mode double invocation and fast unmounts otherwise bill you for objects that never existed.
- **Not every vendor `error` event is fatal.** A live map fires it for one 404 tile or a missing sprite and recovers on its own. Treat only a failure *before* first load as fatal — find out what routinely fires an event before you handle it.
- **Any teardown path must actually dispose.** A map marked "failed" but never `.remove()`d leaves a live WebGL context on a hidden node, still fetching billable tiles — the exact cost the work existed to prevent.

## 7. The fallback has to be mounted, free, and recoverable

Render the thing from data you already have: an inline SVG of the route, a static placeholder, a table instead of a chart. Zero network, and a rate-limited visitor still sees the shape of what they came for, plus one line saying why it is paused.

Three rules:

- **Overlay the fallback; never substitute it in a sibling render branch.** If an effect guards on `ref.current`, the ref'd element must be unconditionally mounted. Swapping the map container out for the fallback made `mapContainer.current` null on every later effect run, so a map that hit the cap once stayed a sketch for the rest of the session — and it read as correct, because the first render always worked.
- **Count the window down and offer the retry the moment a slot is free.** Exclude the reasons retrying cannot fix (no key configured).
- **Check the fallback's own math against the least ambiguous input you have.** A Web Mercator projection with longitude in degrees against latitude in radians flattens every route into a horizontal line — and the first course tested was genuinely a near-straight east–west line, so the screenshot looked right. Pick the input whose expected shape is least like the failure mode.

## 8. A spend cap is not a security boundary

Anyone can clear their own storage. What the cap buys is that *ordinary browsers*, including one being refreshed in a loop, stop generating billable requests quickly. Say that in the module header so nobody mistakes it for protection.

The actual boundary lives at the vendor:

- **Restrict the key to your production hostnames** in the vendor dashboard. Without it a copied key is spendable from anywhere and no client-side code can stop it.
- **Set a spend alert** on the account.
- **Keep vendor URLs out of prerendered HTML.** Fetch after mount, client-only. Otherwise the key sits in every static page and a crawler can drive your bill by crawling the site.

## 9. Verify by counting requests

Reasoning about cost is how the two-images-per-view bug survived. Every claim here is a number someone can reproduce:

- Load the page N times with a request counter attached; report requests, not "it caches".
- Pre-seed the storage log with timestamps to test the limiter deterministically instead of hammering it — and age them out to prove the recovery path too.
- Stub the vendor global to verify the expensive path (what options the object is constructed with, how many slots it spends) without a real key. That also catches whether a failed load correctly charges nothing.
- Exercise every fallback by simulating the failure — `Storage.prototype.setItem` throwing, `indexedDB` undefined — rather than reasoning about it. A fallback path is untested code until you have run it.
