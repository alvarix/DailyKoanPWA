# 008 — Notification timebox and decision gate

**Status:** active
**Opened:** 2026-11-27T13:57Z
**Budget:** 6 hours hands-on engineering. Hard stop.
**Decision:** at or before the stop, choose continue / refactor / abandon.

This document is the ledger. I update it at the end of every work session and
state the remaining budget before doing anything else. If the number is wrong,
say so and I will correct it.

---

## 1. The stop rule

Six hours of hands-on engineering time on notification reliability. At zero,
we hold a decision review. No work begins after zero without a recorded
decision to extend, and extending requires a written reason in section 6.

**Calendar waiting is not engineering time.** Three verification mornings take
three days regardless of code effort. They are tracked in section 5 and do not
consume the 6 hours. They are also the reason a "wait and see" answer is
expensive — each one costs a day, so we only spend one when the code under test
is verified live.

**Counted:** reading, writing, testing, deploying, diagnosing.
**Not counted:** your time on the phone, journal runs you paste, my idle time.

---

## 2. Budget allocation

| # | Work | Allocation | Why this order |
|---|---|---:|---|
| 1 | Delivery tracing (`delivery_trace.py`, worker receipts, v5) | 2.5h **spent** | Without it, every subsequent failure is a guess. Already built on `fix/007-notification-delivery-tracing`. |
| 2 | Launch-time subscription reconcile | 1.0h | ID: the endpoint is already `INSERT OR REPLACE`. Kills the "server forgot my phone" class outright. |
| 3 | Honest bell (local + server agreement) | 0.5h | Stops the UI asserting a state it never verified. |
| 4 | `mark_pushed` gating (never consume a day on zero sends) | 0.25h | Turns silent 24h skips into retries. |
| 5 | Two verification mornings + one post-update morning | calendar only | The actual acceptance test. |
| 6 | Reserve for whatever the trace reveals | 1.75h | Deliberately unallocated. Do not spend it on guesses. |

Items 2–4 are surgical edits to `templates/index.html`, `app.py`, and
`push_sender.py`. All three are independently reversible and none touch the
koan corpus, the bookmark, or the notification text.

---

## 3. Ledger

Hours are cumulative. "Bought" is what the spend produced, not what I intended.

| Date (UTC) | Item | Hours | Cumulative | Remaining | Bought |
|---|---|---:|---:|---:|---|
| 2026-11-27 | 007 review: 4 subagent reviewers, doc 007 written | 1.5 | 1.5 | 4.5 | Documented 5 concrete defects; ruled out timer and provider rejection as causes |
| 2026-11-27 | Doc 007 intro + technical flow sections | 0.5 | 2.0 | 4.0 | Shared model of the 5 stages; identified "On" ≠ registered |
| 2026-11-27 | Delivery tracing build (branch `fix/007-notification-delivery-tracing`) | 2.5 | 4.5 | 1.5 | Per-send correlated receipts: targeted → accepted → received → display_requested |
| 2026-12-17 | N4 zero-acceptance retry guard and focused tests, local only | Not measured | Unknown | At most 1.5 | Prevents zero accepted sends from consuming the day; not yet verified live |
| 2026-12-18 | N2 prerequisite: preserve subscription identity on repeat registration, local only | Not measured | Unknown | Unknown | Tested in-place update; launch-time reconciliation remains unimplemented |

**Remaining: unknown, at most 1.5 hours.** The unmeasured work may have exhausted the budget; reconstruct it or agree on an extension before additional reliability work.

Spent items 2–4 in section 2 total 1.75h, which exceeds the remaining 1.5h.
That is intentional, not an error: the 6h cap is now binding and the decision
point is close. Section 4 is the plan for how to use 1.5h.

> **Assumption to confirm:** I counted the review docs and the tracing build as
> already spent (4.5h). If you intended the 6h to start from today's decision,
> remaining is 6.0h. One line from you changes this table.

---

## 4. The 1.5 hours that remain

Ordered, each independently abandonable. Stop at the first item that does not
work and go to the decision gate rather than pushing on.

1. **Commit and deploy the tracing branch (0.25h).** It exists, tests pass,
   it is already reviewed. Undeployed instrumentation has bought nothing.
   Includes the SQLite backup — migration v3 drops settings the old code reads.
2. **Reconcile + honest bell (1.0h).** The two changes most likely to end the
   misses, and the only two that address a defect confirmed by reading the code
   rather than inferred from a log.
3. **`mark_pushed` gating (0.25h).** Do it last; it is small and the least
   likely to be the cause.

**If the trace shows the worker never received the push**, item 2 will not fix
it. Stop, and treat the decision gate as "the transport is not reliable enough
for this app" rather than spending the reserve.

---

## 5. Verification calendar

| Run | Requires live worker | Consumes budget |
|---|---|---|
| 1st scheduled send after deploy | v5 confirmed by `curl` | No |
| 2nd consecutive scheduled send | unchanged | No |
| 3rd, after a routine worker update | unchanged | No |

A manual test push is evidence of the transport, never of reliability. It does
not count toward the three.

---

## 6. Decision gate

Evaluated at 0 remaining, or earlier if the trace proves the transport is
unreliable. Written answer required for whichever is chosen.

| Option | Choose when | Cost after gate |
|---|---|---|
| **Continue** | All three scheduled sends land on the same install after items 2–3. Defects were registration and dedupe, both now closed. | Ongoing maintenance only |
| **Refactor** | Trace shows sends accepted and received, but display is inconsistent — the failure is inside the worker or snapshot path. | 8–16h to move held state server-side per install |
| **Abandon** | Trace shows accepted-then-never-received on a stable subscription more than once. That is Apple's push service, not our code, and no amount of our engineering changes it. | Remove claims of reliable notifications from README; keep the app as a reader |
| **Extend** | Only with a written reason naming a specific unverified hypothesis and the hours it needs. | Adds to the 6 |

The refactor option means the sender stores each install's held bookmark and
puts the text in the payload directly. It removes the worker's dependency on a
device-local snapshot but keeps the same transport, so **it cannot fix a
delivery failure** — only a display failure.

---

## 7. Anti-quagmire rules

Each of these exists because it already cost time.

1. **Never reinstall to diagnose.** It destroys the evidence and resets the
   clock. If I suggest it, refuse.
2. **Verify the live worker version before any test.** `curl -fsS …/sw.js`.
   Two days were spent testing v2 while v4 sat in git. Git push does not
   deploy this droplet.
3. **Never trust "accepted" as "displayed."** Different stages, different
   evidence.
4. **No cosmetic work inside the budget.** The title line, "From Daily Koan",
   and snapshot wording wait. They are not the reason for the misses and they
   will change anyway if we refactor.
5. **One diagnostic cycle per day maximum.** The schedule sets the rate, not
   effort. Doing more in a day cannot shorten it.
6. **No fourth subagent reviewer** on this problem. Four returned no verdict;
   the one shallow review that worked was scoped to 32 lines. Narrow scopes
   only.

---

## 8. Session close-out

At the end of each session I append a ledger row, restate remaining hours, and
state whether anything is deployed and verified live. No commit, push, or
deploy happens without your say-so except where AGENTS.md already authorises
it.
