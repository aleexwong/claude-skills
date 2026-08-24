---
name: client-trust-boundary
description: Work out which of an app's rules actually hold, when most of the app runs in a browser the user controls — authorization pushed into database security rules rather than component code, public bundle keys separated from ones that must be proxied, redirect and upload validation that cannot be edited away, rate limits described honestly as UX rather than enforcement, and response headers as the cheapest boundary you own. Use when adding a Firestore/Supabase collection or security rule, when a check lives in client code, when an env var ships to the browser, when handling a returnTo or other user-supplied URL, when adding client-side rate limiting or file validation, and when security-reviewing a client-heavy or BaaS app.
metadata:
  author: aleexwong
  version: "0.1.0"
---

# The client enforces nothing

In an app where most logic runs in the browser, the only code an attacker cannot edit is the code on the other side of a network boundary: your database's security rules, your edge config, your server. Everything else is a suggestion rendered at 60fps.

This is not a reason to distrust client code — it is a reason to know which side each rule is on. One question, asked of every rule in the app:

> **Which side runs this, and what happens if the client simply doesn't?**

If the answer is "nothing stops them", the rule is a UI affordance. That can be fine. What is not fine is not knowing.

## Authorization: rules are the boundary, and rules are code

A check like this reads as authorization and is not:

```ts
const data = docSnap.data();
if (!data.userId || data.userId !== userId) {
  throw new Error("You are not authorized to delete this route");
}
```

Any authenticated user opens DevTools and calls the SDK directly. The real check is a database rule, and the rule belongs in the repository — version-controlled, reviewed, diffable — not typed into a console where nobody can see it changed.

```
match /user_training_plans/{planId} {
  allow create: if request.auth != null
    && request.resource.data.userId == request.auth.uid;
  allow read, update, delete: if request.auth != null
    && resource.data.userId == request.auth.uid;
}

// Deny everything else by default.
match /{document=**} {
  allow read, write: if false;
}
```

Three things that make this pass review:

- **`request.resource.data` on create, `resource.data` afterwards.** Create has no existing document, so the only place the owner id can come from is the incoming write — which is exactly why create must pin it to the requester's uid, or one user can write a document owned by another.
- **A default-deny catch-all at the bottom.** New collections are then closed until someone opens them deliberately.
- **State the read policy per collection, out loud.** "Public read, owner write" is a legitimate choice for a shared route; it is a bad accident for a bookmark. Write the intent in a comment above each match block so the next reader is choosing, not inheriting.

### The rules shape the client code, and the client code has to know

Two consequences that cost a session each if you find them at runtime:

**A read rule keyed on `resource.data.userId` denies a `get` on a document that does not exist yet.** So a read-before-write probe — "does this already exist?" — fails permission-denied on every *first* save. Decide first-versus-repeat from in-memory state instead, and say so where the missing `getDoc` would otherwise look like an omission.

**Key single-per-user documents on the uid itself.** For an onboarding profile or a settings doc, make the doc id the uid and gate on `request.auth.uid == docId` for read and delete, so a brand-new user can `getDoc` their own not-yet-existing document without a denial. Keep the field pinned on write as well.

**Expect `permission-denied` as an ordinary outcome, not an error.** A draft restored from local storage on a shared device can carry an id owned by whoever signed in last. The rules correctly reject the write; the right response is to re-save under a fresh id, not to surface a failure.

## Secrets: two categories, and one that quietly moved

Anything prefixed `VITE_`, `NEXT_PUBLIC_`, `REACT_APP_` is public. Sort every key into one of two piles and treat them differently:

| Pile | Examples | Handling |
|---|---|---|
| Must never reach the browser | LLM APIs, payment, anything with unmetered spend or account-wide scope | Proxy through your own endpoint; the client sends its user token, the server holds the key |
| Public by design | Maps, analytics, BaaS web config | Ship it — but restrict it by referrer/host at the vendor, and cap it (see `metered-vendor-api`) |

Then check for the third pile nobody lists: **a file still holding the old client-side path.** A deprecated `gemini-auth.ts` that fetched the model API with `import.meta.env.VITE_GEMINI_API_KEY` in the URL sat unimported in the codebase after the key moved server-side — one `import` away from leaking to every visitor, and its type declaration was still advertising the variable. Unimported is not disabled. Delete the file and the declaration in the same commit.

## User-supplied URLs

A `returnTo` parameter handed straight to `navigate()` is an open redirect: a link like `/register?returnTo=https://evil.example/phishing` lands your freshly-authenticated user on somebody else's page wearing your flow.

```ts
export function isValidRedirect(path: string): boolean {
  if (!path || path.startsWith("//") || path.startsWith("http")) return false;
  return path.startsWith("/");
}
```

Relative-only is the right shape. Tighten it further before you trust it broadly:

- Reject backslashes too (`/\evil.example` is normalized to a protocol-relative URL by browsers), control characters, and anything that decodes into either.
- Validate **after** decoding, since the value arrives percent-encoded, and validate at every consumer — login, register, and the guard that mints the parameter.
- **Carry intent in a separate flag, not in the destination.** `?savePlan=true` alongside a validated internal path is a much smaller surface than encoding an action into a URL you then follow.
- Prefer an allowlist of known paths where the set is small enough to enumerate.

## Client-side limits are UX; say so at the definition

Upload caps (15/day, 10/hour), file-size checks, extension checks, debounce, disabled buttons — all of these are worth having and none of them are enforcement. They keep honest users from making expensive mistakes and give the UI something true to say. They are bypassed by anyone calling the SDK directly.

Write the honest sentence in the module header — *"this is a spend/abuse cap on ordinary browsers, not a security boundary; the boundary is X"* — and either pair each one with its server-side twin or record the exposure deliberately. A limit whose status nobody wrote down gets cited in a review as protection it never provided.

While you are there, check that the guard can fire at all (see `verify-before-claiming`): a request-size check that calls `JSON.stringify(req.body)` has already paid the cost it claims to prevent, a timeout that `throw`s inside `setTimeout` lands outside the `try/catch` and aborts nothing, and a regex denylist against prompt injection is reworded around in one attempt.

## Parsing what users upload

Browser `DOMParser` will not do external-entity expansion, so XML uploads are safer than they look — but "not XXE" is not "safe". Validate structurally after parsing: required root element, expected child shapes, a node-count or depth ceiling, and an explicit rejection of `script`, `object`, `embed`, `iframe` if any of the parsed content is ever reflected into the DOM. Size-limit before parse, not after.

## Headers are the cheapest boundary you actually own

Six lines of platform config, no application changes:

```
X-Frame-Options: DENY
X-Content-Type-Options: nosniff
Strict-Transport-Security: max-age=31536000; includeSubDomains
Referrer-Policy: strict-origin-when-cross-origin
Permissions-Policy: camera=(), microphone=(), geolocation=()
Content-Security-Policy: default-src 'self'; …
```

Writing the CSP is worth the afternoon for a second reason: **`connect-src` is a forced inventory of every third party your app talks to.** You will find hosts you forgot you shipped. Build it from what the app actually loads (auth popup origins in `frame-src`, blob workers in `worker-src`, data URIs where fonts or images need them), deploy it in report-only first, then enforce.

## Deletion is part of the boundary

Deleting the auth record deletes the login, not the data. Every per-user collection needs a deletion path — a triggered function on account deletion, or a batched client-side delete *before* the auth record goes — or the account "deletion" leaves an orphaned corpus keyed to a uid that no longer resolves. That is a privacy commitment you have already made in your policy page.

## Reviewing an app you did not write

Enumerate, then ask the one question of each list:

1. **Every collection** — is there a rule, is it in the repo, does create pin ownership, is there a default deny?
2. **Every env var reaching the bundle** — which pile, and is the public one host-restricted?
3. **Every value from `location`/`searchParams`** that reaches `navigate`, `fetch`, `innerHTML`, or storage.
4. **Every check phrased as a limit or permission in client code** — enforcement, or affordance?
5. **Every external script tag and CDN load** — pinned version, integrity attribute, and in the CSP.
6. **Every deletion path** — what is left behind.

Report findings with the file, the line, the concrete attack, and the smallest fix that closes it. Then re-check months later: the review that produced this list had its critical findings shipped, and the value of that is only visible because the findings were specific enough to close.
