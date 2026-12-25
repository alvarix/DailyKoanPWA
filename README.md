# Daily Koan PWA

A minimal, Zen-inspired progressive web app that shows koan text in a daily notification on your iOS Home Screen. No accounts, no tracking, just a single moment of clarity.

## Run locally

From the project root, run:

```sh
venv/bin/python app.py
```

```
PORT=5001 venv/bin/python app.py
```

Open <http://127.0.0.1:5000>. Press `Ctrl+C` to stop. First time here? Follow [Getting Started](#getting-started) first.

## Features

- **Held or Daily koan**: Hold keeps your reading position on this device. Open any case and choose **Set bookmark here** to save it and switch to Hold. Next advances in order; Random lets you browse without moving the bookmark. Daily rotates deterministically by UTC date. Change modes in the drawer.
- **Delivery as data**: the push arrives once a day at your chosen local time (`push_time` + `push_timezone` in the drawer, DST-correct); the systemd timer ticks hourly and the settings gate decides which tick sends
- **Ordered progression**: Next steps through the current reading order (Mumonkan → Blue Cliff Record → others); Random browses without moving the bookmark.
- **About and index**: **Settings → About & koan index** opens a bottom drawer at the introduction. **Contents** beside Next opens the same drawer at the koan index. Close it or press Escape to return to the reader; `/about` and `/contents` also work as direct links.
- **Push Notifications**: iOS Home Screen apps (16.4+) and compatible desktop browsers. The bell shows On after the server confirms registration; Unverified means the app could not confirm setup. On does not guarantee that the next alert will be displayed.
- **Contents**: browse all 48 *Mumonkan* cases, all 100 *Blue Cliff Record* cases, and seven standalone readings. Opening a case from Contents doesn’t move your held bookmark. Each numbered case includes source-linked English paraphrases of its verse and selected commentary. These are not complete translations of the editions’ apparatus. See the [editorial notes](docs/013--llm--status--commentary-and-verses.md).
- **Full Koan Page**: Title, source, dual commentary, and verse — collapsed by default, calm to open
- **Night Mode**: follows your system appearance by default; System/Light/Dark per device in the drawer
- **Offline-First**: Add to Home Screen; works offline via service worker
- **Modern Stack, Zero Build Step**: Tailwind, Alpine.js, and HTMX served from CDN; no npm build required
- **Self-Hostable**: < $6/mo on a DigitalOcean droplet

The bookmark meter shows your position **within the bookmarked collection**, not the number of koans you have read.

### Which icon do I change?

- `static/apple-touch-icon-v4.png`: iOS Home Screen artwork. Export a 180×180 PNG from the current art and change its filename and all `apple-touch-icon` links when replacing it. Verify the new URL and Safari’s **Share → Add to Home Screen** preview after deployment; an existing tile may keep its install-time image.
- `static/icon-192.png`: reader/About favicon, smaller PWA manifest icon and requested notification icon where supported. `static/icon-512.png` is the larger manifest icon and the source for the current Apple touch export.
- `static/badge-72-v2.png`: small notification badge where supported, **not** the iOS Home Screen icon or the numeric unread count. `static/avatar-cat.svg` is artwork, not a runtime icon URL.

## Getting Started

1. Clone the repo
2. Create a virtualenv: `python3 -m venv venv && source venv/bin/activate`
3. Install deps: `pip install -r requirements.txt`
4. Use the included icons. `init_icons.py` is an optional placeholder generator and **overwrites all three icons**; don't run it if you want to keep the artwork.
5. Generate VAPID keys: `python3 init_vapid.py`
6. Initialize the database: `python3 init_db.py` (also seeds the `settings` table)
7. Start the dev server: `FLASK_DEBUG=1 python3 app.py`
8. Open `http://127.0.0.1:5000` in Safari, add to Home Screen, then tap the **bell**

## Project Structure

```
DailyKoanPWA/
├── app.py              # Flask backend (routes, subscriptions, push)
├── koan_selector.py    # Shared koan selection + settings state (app & push sender)
├── push_sender.py      # Timer-run push broadcast
├── init_db.py           # Create subscriptions.db + settings defaults
├── init_vapid.py       # Generate VAPID keys for Web Push
├── init_icons.py       # Generate placeholder PWA icons
├── koans.json          # 155 readings; group/order for reading, id/slot for links
├── requirements.txt    # Python dependencies
├── mockup.html         # Standalone design mockup (0.1.5 reference)
├── templates/
│   ├── index.html      # Koan page and settings drawer
│   ├── about.html      # About and read-only koan index
│   ├── contents.html   # Numbered case lists and standalone koans
│   └── _theme.html     # Shared theme bootstrap
├── static/
│   ├── manifest.json   # PWA manifest
│   └── sw.js           # Service worker (push + offline)
├── tests/
│   ├── test_app.py           # Route tests (mode, next, settings, deep links)
│   ├── test_koan_selector.py # Selection/settings state tests
│   └── test_push_sender.py   # Payload truncate tests
└── docs/
    ├── 000--diagram--llm.md                        # file map (mermaid: runtime + push decision)
    ├── 002--usr--TWEAKS.md   / 002--llm--TWEAKS.md    # executed tweak spec
    ├── 003--llm--KOAN_PROGRESSION.md                   # progression analysis (gates, corpus, componentization)
    ├── 001.2--llm--STANDALONE_DROPLET_DEPLOYMENT.md    # separate-droplet deploy (isolated failure domain)
    ├── 001.3--usr--standalone-droplet-checklist.md      # 001.2 execution checklist
    ├── 001.11--llm--MIGRATE_TO_FORGE.md                  # standalone -> Forge, with rollback
    ├── 001.12--usr--migrate-to-forge-checklist.md        # 001.11 execution checklist
    └── adr/                                             # architecture decision records (why, not how)
```

Run the tests: `venv/bin/python -m unittest discover -s tests` and `node --test tests/*.cjs`.

## Deployment

Three runbooks, in execution order:

1. [docs/001.2--llm--STANDALONE_DROPLET_DEPLOYMENT.md](docs/001.2--llm--STANDALONE_DROPLET_DEPLOYMENT.md) — deploy on a fresh, isolated DigitalOcean droplet (recommended path; a mistake cannot touch the Forge droplet or its client sites). Execution checklist: docs/001.3--usr--standalone-droplet-checklist.md
2. [docs/001.11--llm--MIGRATE_TO_FORGE.md](docs/001.11--llm--MIGRATE_TO_FORGE.md) — later, once stable: switch the standalone droplet to the Forge-managed droplet, configured the same way as wmw. Execution checklist: docs/001.12--usr--migrate-to-forge-checklist.md
3. [docs/001.1--llm--FORGE_DEPLOYMENT.md](docs/001.1--llm--FORGE_DEPLOYMENT.md) — the 2026-10-24 nginx postmortem; its Section B safety rules are mandatory reading before any Forge nginx edit

For droplet maintenance, see [automatic security updates](docs/006.2--llm--droplet-auto-updates-recap.md) and [update email formats and verification](docs/006.5--llm--status--update-email-format.md).

## Requirements

- Python 3.9+ (venv runs 3.9.6; pyproject/ruff target `py39`)
- iOS 16.4+ for Web Push notifications (must be installed as Home Screen PWA)
- HTTPS in production (required by Web Push API)

## License

MIT
# DailyKoanPWA

For missed notifications, see [the delivery investigation](docs/007--llm--bug-no-notifications.md) and [the tracing deploy and test guide](docs/007.1--llm--delivery-tracing-deploy.md).
