# 007 — Bug: no notifications

**Status: Open — release blocker.** A daily koan app must deliver reliably without reinstalling. This report does not change production or assume the cause is known.

## How notifications should work

You install Daily Koan on your iPhone’s Home Screen and turn on notifications once. With your permission, the iPhone creates a subscription and the app registers it with the droplet. The app should say **On** only when that setup is complete. You shouldn’t have to open the app every day, turn notifications back on after a normal update, or reinstall it to keep receiving them.

Once a day, at your configured local time or the next hourly check, the droplet sends a push to your iPhone. It can arrive even when the app is closed. In **Hold** mode, the notification shows the text of the koan you’ve saved on that phone; in **Daily** mode, it shows today’s koan. The app doesn’t add a title unless one is required; iOS may still show the app name. Tapping the notification opens the app at that koan.

If the phone loses permission or its subscription is no longer registered, the app should tell you what needs fixing instead of continuing to say **On**. A push accepted by the delivery service is not the same as a notification appearing on the phone.

### Technical flow: from enabling notifications to tapping the banner

| Stage | Files and logic | What success means |
| --- | --- | --- |
| 1. Install the worker | `templates/index.html` registers `/sw.js`. `app.py:service_worker()` serves `static/sw.js` at that root URL so the worker can handle the app’s pages and push events. | The worker is active on the phone. The version served by the droplet and the version running on the phone are separate checks. |
| 2. Register the phone | `templates/index.html:toggleNotifications()` asks iOS for permission and uses the app’s VAPID public key to create a `PushSubscription`. It POSTs that subscription to `app.py:api_subscribe()`, which stores the endpoint and encryption keys in SQLite’s `subscriptions` table (`init_db.py`). | There is a local subscription **and** the droplet has the matching record. Today the UI does not verify both; see the registration gap below. |
| 3. Save the held text | The page keeps the reading position and mode in `localStorage`. `templates/index.html:saveNotificationSnapshot()` copies the mode and, in Hold, the text at that bookmark into device-local CacheStorage. The worker can read that cache when the page is closed, but it cannot read `localStorage`. | The snapshot reflects the bookmark, not a Random or deep-linked koan you happened to view. The held bookmark never goes to the droplet. |
| 4. Decide whether to send | On the droplet, `dailykoan-push.timer` starts `dailykoan-push.service` hourly. `push_sender.py:main()` calls `koan_selector.py:select_push()`, which checks the configured local time and the `last_push_date` in SQLite. If due, the sender reads the registered subscriptions and sends a Web Push to each one, signed with the VAPID private key. The payload carries public Daily text, a fallback message, and `/` as the tap target. | The push provider accepted the send for the matching endpoint. That is not proof of receipt or display. The current sender marks the day after the loop even if no send was accepted. |
| 5. Show and open the notification | iOS wakes `static/sw.js` for the `push` event. `showKoanNotification()` reads the snapshot and chooses held text, Daily text, or the fallback, then calls `showNotification()` with an empty custom title. On tap, the worker opens `/`; the page’s `resumeHeld()` reads the bookmark and navigates to `/koan/<index>` in Hold mode. | The phone displays the expected text. Tapping opens the app, which resumes the device’s current saved position. |

In short: **phone → droplet registry → hourly sender → push provider → phone’s service worker → iOS notification**. The banner body is chosen at the last stage; registration and delivery can succeed even if the wrong text appears.

## Dec 14 update — settings review and observation

Alvar found that Daily Koan was still selected for Scheduled Summary in another iPhone setting after he thought he'd disabled summary delivery, and turned that selection off. On Dec 13, the trace recorded provider acceptance, worker receipt, and a successful display request; whether the notification was seen that day is not established by the trace. On Dec 14, Alvar reported seeing the scheduled notification, with the same successful trace. This is encouraging but does **not** prove that Scheduled Summary caused every earlier miss. Continue observing the same install for two to three scheduled notifications without further changes; record each date, expected and actual time, and whether the notification was visible and contained the held koan.

Earlier context: on Dec 10 a manual push to subscription 11 appeared after reopening the app without re-subscribing; on Dec 11 two manual sends reached the worker at the same second, one after a 59-second delay. On another morning the worker requested display but no notification was observed. These are separate clues, not proof that reopening, force-closing, or summary settings caused the misses. Alvar's partner reported continued delivery on her phone.

### iPhone settings review before changing app code

Settings names and paths vary by iOS release. Record the iOS version, which Home Screen installation is being tested, the current settings and the time **before** changing anything. Inspect only; change one setting at a time where feasible and record each change. Don't reinstall, clear website data, toggle the subscription, or remove duplicate entries just to diagnose.

1. **App permission and presentation:** In Settings → Notifications → Daily Koan, check Allow Notifications, Lock Screen, Notification Center and Banners; note banner style, sounds and badges. An alert can be absent from the Lock Screen yet present in Notification Center. Record any duplicate Daily Koan entries rather than assuming which belongs to this install.
2. **Scheduled Summary:** Check Settings → Notifications → Scheduled Summary and the Daily Koan-specific notification settings for any summary or delivery choices. Record the summary switch, summary times, and whether Daily Koan is selected in every relevant place. Alvar found a separate selection after the first check; don't assume a single screen establishes the full state. A successful worker display request does not prove the user saw an immediate alert.
3. **Focus / Do Not Disturb:** Note the active Focus, its schedule and app allow/silence lists. Daily Koan appeared three times in Alvar's list, one without an icon; their identity is unconfirmed. Record all three and whether they are allowed or silenced. Note the Time Sensitive setting, but do not assume the app's pushes have iOS time-sensitive interruption level merely because this switch is enabled.
4. **Screen Time / Downtime:** Record whether Downtime is enabled, its schedule and whether Daily Koan appears under Always Allowed. This is separate from Focus. If missing from the list, document it; don't assume why or that allowing Safari covers the Home Screen app.
5. **Operating conditions:** Record whether the phone was locked, online, in Low Power Mode, recently updated or restarted, and whether the app was backgrounded normally or swiped closed. A Home Screen app and a Safari or desktop tab may have separate storage and settings. Verify a suspected lifecycle cause with a controlled comparison, not an assumption about platform behavior.
6. **Correlate before intervening:** Check the scheduled attempt for the *current* subscription using `sudo -u koan bash /opt/dailykoan/commands.sh trace 11` on the droplet (verify the ID if the install or subscription changed). Provider acceptance, worker receipt, and a resolved display request are different stages; missing receipts can also be delayed or fail to report. Check Notification Center and the user's actual observation separately. Never paste endpoint URLs, subscription keys, receipt tokens, or unfiltered logs.

For a controlled test, keep the phone and app state comparable and record banner and Notification Center results. Clear an earlier test notification **after noting it** when testing presentation, since the app reuses a notification tag. If testing replacement itself, leave the first notification in place. Manual tests do not count as scheduled-delivery acceptance.

## What happened

- Alvar reports another apparent deregistration without a code change. It is not yet known whether iOS lost permission, the installed app lost its local subscription, the server lost the matching record, or the banner was simply missing. Capture the exact symptom before repair.
- Alvar recalls that notifications seemed to work before Hold. Treat that as a regression lead, not proof that Hold changes subscriptions.
- On Nov 26 at 10:00 UTC, the sender reported **3 accepted, 0 failed, 0 removed**. That does not identify which subscription belonged to the affected install or prove device delivery. Subsequent runs skipped as already delivered.
- A reinstall **after** that send received a targeted test push. The fallback banner was a separate finding: production still served worker **v2** because Git push had not deployed the droplet. Alvar then reported pulling and restarting; the active worker on the phone was not independently verified.

**Plain English:** “On” currently means the phone has a subscription, not that the droplet has the same one or that iOS will show tomorrow’s banner. A successful send log means the push provider accepted a message, not that the phone showed it.

## Findings from four reviews

| Lens | Finding and limits |
| --- | --- |
| iOS / WebKit lifecycle | Check OS permission, the installed app’s local subscription, active worker version, and Notification Center separately. `checkSubscription()` only checks the local subscription when called; it does not reconcile with the server. There is no evidence here that an iOS storage policy or timeout removed this subscription. |
| Server / SQLite delivery | The sender intends to delete only confirmed 404/410 subscriptions; Nov 26 showed no removals in that run, not that the affected endpoint was present. Separately, `mark_pushed()` runs after a completed loop even with zero accepted sends, suppressing later retries. That is a real reliability defect, but did not explain the three-accepted run. Retrying a mixed result needs per-subscription accounting to avoid duplicates. |
| Pre-Hold regression | Delivery cadence, notification title and worker content changed across releases; compare them independently. Verify live and active versions rather than using Git state as proof. Check for VAPID mismatch only if supported by deploy history or provider rejection; never regenerate keys as a diagnostic. |
| Incident verification | Capture the failing installation before changing it. Counts alone cannot show whether it was targeted; use a short server-generated pseudonymous identifier for an exact match if adding diagnostics, and record classified outcomes rather than raw provider messages. |

**Concrete registration gap:** `templates/index.html` sets “On” after `/api/subscribe` resolves without checking `response.ok`. A rejected HTTP response can therefore leave “On” with no server record. Even a network failure after local creation can leave a local subscription that looks “On” at the next load. Fixing the status and making registration safely retryable are candidates; this gap has not been confirmed as the incident cause.

## Evidence to collect at the next miss

**Before reinstalling, toggling, or clearing data:** note local time/timezone, whether the installed app says On or Off, iOS notification permission and whether the notification is in Notification Center. If opening the app changes what you see, record both states. Check the live worker version and the scheduled attempt near that time; do not paste raw logs, endpoints, keys, or subscription JSON. Do not rotate VAPID, clear dedupe, or broadcast a test.

| Observation | What it narrows down |
| --- | --- |
| Permission denied or no local subscription | iOS/app subscription state. Record which one; do not infer either from a missing banner. |
| Local subscription present, no matching server row | Registration/registry drift. Server row counts and creation time are not exact identity checks. |
| Matching row present, but scheduled job skipped or rejected | Timing, dedupe, or provider failure. Capture the reason and outcome for that subscription. |
| Matching subscription accepted; no notification in Notification Center | Device reception/worker/display remains unresolved. A targeted test to that same install can narrow it, without changing daily dedupe. |
| Banner appears but body is fallback | Delivery worked; check the active worker and held snapshot rather than reinstalling. |

For a pre-Hold comparison, change as little as possible: use the same install, VAPID keys and current worker with a controlled plain-text test payload versus a held-content test. That isolates the content path from delivery; it does not recreate the old cadence. Compare scheduled timing separately from historical logs. Do not roll production back merely to reproduce the old banner.

## Acceptance and release risk

Keep the issue open until there is a demonstrated failure mode and a verified fix. Require **at least three consecutive scheduled notifications** on the same iPhone install, with no reinstall, re-enable, or manual sends substituting for scheduled delivery. Include one scheduled window after a normal worker update without re-subscribing. Confirm that the app can distinguish a lost or unregistered subscription from an enabled one; test recovery from a failed registration and verify that tapping the Hold notification opens the saved koan. A clean run without reproducing the original fault is encouraging, not proof of root cause.

**Confidence:** high that exact-subscription evidence will narrow the fault; low confidence in a root cause today. Highest risks are registry mismatch, accepted delivery without display, and retries producing either missed days or duplicates. Preserve the install and use read-only checks first; back up SQLite before future migrations and keep deployment separate from Git push.

## Nov 27 follow-up

The scheduled job reported four accepted sends at 10:00 UTC. The bell was On and Notification Center was empty. A later targeted push on the same unchanged install displayed the held koan. Service user, working directory, sender path and DB readability matched the manual setup. This narrows the problem but does not prove the exact morning endpoint was targeted. See [007.1](007.1--llm--delivery-tracing-deploy.md) for tracing and deployment.
