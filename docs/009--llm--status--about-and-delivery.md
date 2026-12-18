# 009 — About and delivery gate status

**Implemented locally; not deployed.** The About page describes the app and lists linked cases in the same order as the reader. It highlights the device-local bookmark without changing it. Contact information is deliberately omitted pending Alvar's choice of what to publish. When offline, the existing service worker may fall back to the home page instead of About.

The push sender now leaves the day eligible for retry if no sends were accepted. Once at least one provider accepts a send, the day remains deduplicated, including after partial failures; retrying failed recipients individually would require separate accounting. This changes scheduling behavior and requires real scheduled iPhone verification before declaring it successful. Subscription reconciliation and an honest bell remain open. On desktop, Alvar reported Brave's `AbortError: Registration failed - push service error` on a local-network address; Safari and Chrome showed no error. The Brave cause and actual delivery in the other browsers remain unverified; limit further Brave investigation to ten minutes.

## Tests in plain English

- The About route lists the same case links in order and doesn't change settings; browser-script tests check the saved marker, wrapping, and unavailable storage.
- Sender tests simulate no subscriptions, all failed/gone, a later mixed success, and a third same-day timer tick. No test sends push or modifies production data.
- Run `venv/bin/python -m unittest discover -s tests` and `node --test tests/*.cjs`. Browser automation was unavailable locally; visual and iPhone checks remain pending.

## Risk and recovery

Confidence is high for the tested local contracts, but medium for deployed scheduling and low for end-to-end iPhone delivery until observed. Main risks: (1) a missed or duplicated push from an unexpected sender failure — inspect the scheduled trace and roll back to the known-good revision; (2) stale/offline About fallback — reopen online; (3) unexpected bookmark display — the page does not write bookmarks. No database migration is included; keep a SQLite backup before deploying as routine protection. No deployment or remote change has occurred.
