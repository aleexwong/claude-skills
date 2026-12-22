---
name: guest-first-persistence
description: Let people use a tool before they have an account, and keep their work through the refresh and the sign-in — local drafts that are validated and expired on read, a pending-save handoff that finishes the save for them when they come back authenticated, client-minted document ids so a double click or a racing auto-save writes one record instead of three, and merge semantics so guest progress never wipes what the server already has. Use when a feature works signed-out, when adding sign-in or save-to-account to something anonymous, when work is lost on refresh or at login, when writing localStorage/sessionStorage draft persistence, and when a save flow produces duplicate records.
metadata:
  author: aleexwong
  version: "0.1.0"
---

# Work that survives the sign-in

An account-optional tool has two moments where it silently throws away what someone made: the refresh, and the sign-in. The second is the expensive one — they built the thing, you asked them to sign in to keep it, they did, and it was gone. That is the last session.

Three states, and the transitions between them are the whole problem:

```
guest (local only) ──sign-in handoff──> authenticating ──> signed in (server)
      ^                                                          │
      └────────────── same device, signed out ───────────────────┘
```

## Persist the draft and the inputs, in one module

Put every key in one file per feature, named on a single convention (`app_feature_thing`), so the set is greppable and nothing invents a parallel scheme. Persist both the generated artifact and the inputs that produced it — someone returning to a half-filled form has lost their work just as thoroughly.

Every read validates, because what comes back is not your type:

```ts
export function loadDraftPlan(): TrainingPlan | null {
  try {
    const raw = localStorage.getItem(DRAFT_PLAN_KEY);
    if (!raw) return null;
    const parsed: unknown = JSON.parse(raw);
    if (!isTrainingPlan(parsed)) return null;      // shape from an older release
    if (isRaceDateInPast(parsed.raceDate)) {        // semantically stale
      clearDraftPlan();
      return null;
    }
    return parsed;
  } catch {
    return null;                                    // storage blocked, or corrupt JSON
  }
}
```

- **Type-guard the parse.** A draft written by last month's build is a plausible object with the wrong shape, and it will crash a component three renders later, far from here.
- **Expire on read, and clear while you are there.** A stale draft — a plan for a race that has already happened, a quote past its validity — is worse than an empty form, because it looks current.
- **Wrap every read and write.** Storage throws in private modes and locked-down browsers. A persistence module that can crash the feature it protects is a downgrade; failing to persist is not.

## The handoff: finish the save they already asked for

Clicking "sign in to save" *is* the save request. Do not make them click Save again on the way back.

1. Before navigating, set a pending flag (`setPendingSave()`), and send a validated internal return path: `/login?returnTo=/plan`.
2. On return, when auth has settled and the draft is restored, save automatically — once:

```tsx
const autoSaveAttempted = useRef(false);
useEffect(() => {
  if (authLoading || !user || !plan) return;   // wait for auth to resolve, not just be null
  if (!getPendingSave()) return;
  if (autoSaveAttempted.current) return;        // the effect re-runs; the save must not
  autoSaveAttempted.current = true;
  save(plan, user.uid);
}, [authLoading, user, plan, save]);
```

3. Once the save confirms, clear all of it — draft, inputs, pending flag, guest progress — and only then. Clearing on navigation loses the work if the write fails.

Two things this depends on: an auth context that distinguishes **loading** from **signed out** (a single `user: null` state makes every guarded effect fire once against a user who is merely not loaded yet), and a redirect validator on `returnTo` (see `client-trust-boundary`).

## Idempotency: mint the id on the client

The single highest-value line in this whole pattern:

```ts
await setDoc(doc(db, "user_training_plans", plan.id), { … }, { merge: true });
```

The id is minted when the artifact is generated, so the second Save click, the auto-save racing a manual one, and a retry after a flaky network all land on **one** document. The alternative — letting the database assign an id on every write — turns each of those into another row in the dashboard, and the duplicates are indistinguishable to the user.

If a codebase has both patterns (one feature using client ids, another using an append call), the one that duplicates is the append. Converge them.

## Merge, do not replace

Guest state made before sign-in has to layer onto whatever the server already holds:

- Write with `merge: true` so a re-save adds fields rather than replacing the document — completion ticks already stored survive an empty local map.
- Carry the guest values into the write explicitly (`completedWorkouts: readGuestProgress() ?? {}`) rather than hoping a later sync picks them up.
- **Strip the fields the write owns out of the spread.** A record loaded from the server carries a serialized timestamp shape (`{seconds, nanoseconds}`); spreading it back writes that object over a real server timestamp. Set `createdAt` once on first write and `updatedAt` on every later one, or every edit reshuffles the dashboard's ordering.

## A local draft may not belong to this account

Shared laptop, switched login: the restored draft carries an id owned by someone else, and the security rules correctly reject the write. That is an expected branch, not an error:

```ts
try {
  await write(planId);
} catch (e) {
  if (e instanceof FirebaseError && e.code === "permission-denied") {
    await write(newPlanId());     // save it as this user's own copy
  } else {
    throw e;
  }
}
```

Match the specific error code. A bare `catch` here swallows quota errors and offline failures into a silent duplicate write.

## Pick one convention per codebase

It is easy to end up with two, because each was reasonable the week it was written:

| | Local draft + pending flag | Session blob + query param |
|---|---|---|
| Store | `localStorage`, survives a reload | `sessionStorage`, gone with the tab |
| Handoff | flag read on return | `?savePlan=true` on the return URL |
| Write | `setDoc` on a client id, merge | append, new id each time |
| Result | one record, survives refresh | duplicates, lost on tab close |

Both flows will exist in a real codebase before anyone notices. Name the winner, port the other, and delete the loser's keys — leaving both means the next feature copies whichever file it happened to open.

## What to actually exercise before claiming it works

Each of these is a distinct code path, and reasoning about them is how the gaps got there:

1. Generate as a guest, hard-refresh — the artifact and the inputs both come back.
2. Generate, click sign in, complete auth, return — it saves itself, once, and the dashboard shows one record.
3. Click Save twice fast, and let the auto-save race a manual save — still one record.
4. Re-save a record loaded from the server — the created timestamp and any server-side progress are unchanged.
5. Sign in as a different user with a draft on the device — it saves as a fresh copy instead of failing.
6. Do all of the above with storage blocked — the feature degrades to in-memory and never throws.
7. Delete the record, refresh — no ghost draft resurrects it.
