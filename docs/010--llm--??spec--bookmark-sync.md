# 010 — Opt-in bookmark sync

**Proposed only.** Split from task 4 in 009. **High difficulty, 6–12 hands-on hours**, including browser-to-iPhone testing; excludes calendar/deploy wait.

Sync only the reading bookmark between the website and installed iOS PWA. A username is a label, not authorization: use a private pairing credential rather than passwords or email login. Username-only writes would repeat the shared-bookmark failure described in [ADR 0001](adr/0001-device-local-bookmark.md). Unpaired reading stays local; history, preferences, notification permissions and subscriptions stay out of scope. A closed device’s notification snapshot is not guaranteed to update immediately.

Acceptance: different profiles cannot change one another’s bookmarks; pairing sessions with different bookmarks asks which one to keep; stale offline edits cannot silently overwrite newer progress; unpaired reading still works. Verify on the website and installed PWA. Approve an ADR and back up SQLite before any migration; retain local state as the fallback if sync must be disabled.
