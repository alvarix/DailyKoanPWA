# 014 — Collection meter, iOS icon and notification title

The reader and About now use the same shelves as Contents: Mumonkan, Blue Cliff Record, and Standalone koans. Each bookmark still uses its existing permanent slot. Only the displayed numerator, denominator, and label change; no bookmark migration is needed.

The reader, Contents, and About advertise `/static/apple-touch-icon-v4.png`, an opaque 180×180 PNG exported from the 512px artwork. Renaming the push badge does not change this install icon. See the icon map in `README.md`.

Worker `daily-koan-v7` uses the held snapshot’s title with its held text, or the sender’s public Daily title with its Daily text. When the matching title is missing, it stays blank rather than substituting an unrelated koan. iOS can still show its own app/source attribution; web content does not control that line.

**Local verification:** 55 Python and 18 JavaScript tests passed; the targeted review found no blockers. Tests exercise collection-relative position, served icon dimensions and install links, legacy held snapshots, title/body pairing, and trace reporting. No live push was sent.

**Release status:** Not deployed or verified on iPhone in this session. Once merged and deployed, verify the served worker is v7 and the new touch-icon URL returns the expected art. Open the installed app online to refresh its held snapshot before evaluating the next scheduled notification. Check Safari’s Add to Home Screen preview without deleting the existing install or losing its subscription.

**Risk and recovery:** The code paths are locally verified; OS presentation and install-time artwork caching remain device-dependent. A stale worker or old snapshot can yield no custom title; check versions before reinstalling. No SQLite migration, key rotation, or timer change is involved. Revert the release commit if needed; old code can ignore the added title fields.
