# browser-boundaries

Three things a browser client is not: a careful spender, an enforcement point, or a
durable place to keep someone's work. Each skill is one of those boundaries, the
mechanics that hold it, and the incident that made the mechanics necessary.

Extracted from a client-heavy web app on a BaaS backend — metered maps, public tokens,
security rules, and tools that work signed-out. Nothing in them is about running,
React, or Firebase specifically.

## The skills

### `metered-vendor-api`

A metered key in the bundle turns every mount into a purchase and every F5 into a
billing loop. The ladder: one gateway module (and grep for the call sites that skip
it before you write the invariant into your docs), the cheap primitive by default,
cache and in-flight dedupe *ahead* of the budget check, quantized cache keys so a
scrollbar does not buy a second image, and a rolling burst-plus-sustained budget with
an honest account of what it stops.

Plus the parts that only show up in a request counter: a page that renders placeholder
data and then swaps in the real record buys two images per view, a "failed" map left
mounted keeps fetching billable tiles, and a spend cap in local storage is not a
security boundary — the host restriction on the token is.

### `client-trust-boundary`

One question asked of every rule in the app: which side runs it, and what happens if
the client simply doesn't? Authorization belongs in version-controlled database rules,
not component code — including the two ways those rules shape the client (a read rule
keyed on the document's owner field denies a `get` on a document that does not exist
yet, so read-before-write fails on every first save).

Also: the deprecated file still holding the client-side API-key path, one `import` away
from leaking; `returnTo` validation and why backslashes matter; client rate limits
described honestly as UX at the point of definition; the CSP `connect-src` line that
doubles as an inventory of every third party you forgot you shipped; and what account
deletion leaves behind.

### `guest-first-persistence`

An account-optional tool loses work at two moments — the refresh and the sign-in — and
the second one is the last session that user has with you. Local drafts that type-guard
what they parse and expire when they go stale, a pending-save handoff that finishes the
save on return instead of asking again, client-minted document ids so a double click
and a racing auto-save write one record, merge semantics so guest progress never wipes
the server's, and the shared-device case where the restored draft belongs to somebody
else's account.

## Install

Claude Code:

```
/plugin marketplace add aleexwong/claude-skills
/plugin install browser-boundaries@alex-skills
```

Or copy any of `skills/*/` into your project's `.claude/skills/` directory.

Any agent, via [skills.sh](https://skills.sh):

```
npx skills add aleexwong/claude-skills --skill metered-vendor-api
```

## Using them

`metered-vendor-api` and `guest-first-persistence` trigger while building the feature —
the first time a vendor SDK or a save-to-account flow appears. `client-trust-boundary`
is worth invoking deliberately as a review pass over an app you did not write, and
again whenever a new collection, env var, or user-supplied URL is added.
