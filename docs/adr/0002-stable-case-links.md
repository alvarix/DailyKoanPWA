# 0002 — Canonical case labels and stable case links

## Status

Accepted. Complements [0001](0001-device-local-bookmark.md); no changes to the bookmark key or push payload.

## Context

A case’s number in its source is not its position in the app, especially while the collections are incomplete. Linking from Contents by the current global array index would silently change the destination after a corpus insertion.

## Decision

Render Contents on the server and link by the existing immutable corpus `id` at `/koan/id/<koan_id>`. Show the source `order` as the case number within the Mumonkan and Blue Cliff Record. List other readings separately. Do not group cases into invented Parts or write a bookmark when a reader opens a case link.

Freeze the old zero-based positions as explicit `slot` values and assign new texts unused slots. Slots are permanent: numeric links, API indexes, the legacy settings seed, and local `dk-index` use them. `group` and `order` still govern reading progression. The browser steps through slots in reading order and looks up held notification text by slot. Refresh the service worker’s shell cache so newly installed fallback HTML uses the same order.

## Consequences

Both ID and numeric links survive corpus insertions as long as IDs and slots remain unique and unchanged. Do not recycle a removed slot. Daily continues to hash over the available catalog, so its date-to-case mapping changes with the new size. There is no SQLite migration. Rollout confidence is high for local routes; verify installed-PWA cache refresh and held notification text on a device after deployment. Rolling back to the 14-reading version preserves the original slots but can’t open new readings or restore bookmarks in those new slots.
