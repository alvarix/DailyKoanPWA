"""HTTP and template contracts against an isolated SQLite database."""

import html
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import koan_selector

# Patch the DB path before app.py imports (its module-level ensure_settings
# runs against whatever DB_PATH is at import time).
_TMP = tempfile.TemporaryDirectory()
DB = str(Path(_TMP.name) / "app-test.db")
koan_selector.DB_PATH = DB

import app as app_module  # noqa: E402  (must come after the patch)
from koan_selector import (  # noqa: E402
    get_settings,
    set_values,
)

TOTAL = len(koan_selector.load_koans())


class AppTestCase(unittest.TestCase):
    """Exercise Flask routes without touching the real subscriptions DB."""

    def setUp(self):
        app_module.app.config["TESTING"] = True
        self.client = app_module.app.test_client()
        set_values(push_time="08:00", push_timezone="America/New_York")
        conn = koan_selector.connect(DB)
        try:
            with conn:
                conn.execute(
                    "UPDATE settings SET value = '2' WHERE key = 'current_index'"
                )
        finally:
            conn.close()

    def test_repeat_subscription_preserves_identity_and_updates_keys(self):
        """Re-registering an endpoint must not orphan its delivery traces."""
        from contextlib import closing

        endpoint = "https://push.example.test/stable-endpoint"
        with closing(koan_selector.connect(DB)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS subscriptions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                endpoint TEXT NOT NULL UNIQUE,
                p256dh TEXT NOT NULL,
                auth TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )""")
        payload = {"endpoint": endpoint, "keys": {"p256dh": "first", "auth": "first"}}
        self.assertEqual(
            self.client.post("/api/subscribe", json=payload).status_code, 201
        )
        with closing(koan_selector.connect(DB)) as db:
            before = db.execute(
                "SELECT id, created_at FROM subscriptions WHERE endpoint = ?",
                (endpoint,),
            ).fetchone()
        payload["keys"] = {"p256dh": "updated", "auth": "updated"}
        self.assertEqual(
            self.client.post("/api/subscribe", json=payload).status_code, 201
        )
        with closing(koan_selector.connect(DB)) as db:
            rows = db.execute(
                "SELECT id, created_at, p256dh, auth FROM subscriptions WHERE endpoint = ?",
                (endpoint,),
            ).fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(
            (rows[0]["id"], rows[0]["created_at"]), (before["id"], before["created_at"])
        )
        self.assertEqual((rows[0]["p256dh"], rows[0]["auth"]), ("updated", "updated"))

    def test_push_receipt_is_bound_to_attempt_and_survives_send_outcome(self):
        import delivery_trace

        token = delivery_trace.begin(42)
        url = "/api/push-receipt"
        self.assertEqual(
            self.client.post(
                url, json={"token": "0" * 48, "stage": "received"}
            ).status_code,
            404,
        )
        for _ in range(2):
            self.assertEqual(
                self.client.post(
                    url, json={"token": token, "stage": "display_requested"}
                ).status_code,
                204,
            )
        delivery_trace.finish(token, True)
        from contextlib import closing

        with closing(koan_selector.connect(DB)) as db:
            row = db.execute(
                "SELECT outcome, received_at, display_requested_at, display_failed_at FROM push_trace WHERE id = ?",
                (delivery_trace.trace_id(token),),
            ).fetchone()
        self.assertEqual(row[0], "accepted")
        self.assertIsNotNone(row[1])
        self.assertIsNotNone(row[2])
        self.assertIsNone(row[3])

    def test_about_lists_real_deep_links_in_progression_order(self):
        """The index uses the same ordering as the reader without changing state."""
        from html.parser import HTMLParser

        class IndexLinks(HTMLParser):
            def __init__(self):
                super().__init__()
                self.links = []

            def handle_starttag(self, tag, attrs):
                values = dict(attrs)
                index = values.get("data-koan-index")
                href = values.get("href")
                if tag == "a" and index is not None and href is not None:
                    self.links.append((int(index), href))

        before = get_settings()
        response = self.client.get("/about")
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        self.assertIn('content="noindex"', page)
        self.assertIn(f"contains {TOTAL} koans", page)
        self.assertIn("Case 26", page)
        self.assertIn("Case 22", page)
        parser = IndexLinks()
        parser.feed(page)
        self.assertEqual(
            parser.links, [(k["slot"], f"/koan/{k['slot']}") for k in load_koans()]
        )
        self.assertEqual(get_settings(), before)
        for _, url in parser.links:
            self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(get_settings(), before)

    def test_reader_and_about_link_to_author_and_changelog(self):
        """Readers can reach the author's site, email, and project history."""
        reader = self.client.get("/").get_data(as_text=True)
        about = self.client.get("/about").get_data(as_text=True)
        self.assertIn('href="https://alvarsirlin.com"', reader)
        self.assertIn('href="https://alvarsirlin.com">Alvar Sirlin</a>', about)
        self.assertIn('href="mailto:alvar@alvarsirlin.com"', about)
        self.assertIn(
            'href="https://github.com/alvarix/DailyKoanPWA/blob/main/CHANGELOG.md"',
            about,
        )

    def test_about_dialog_contains_index_on_reader_deep_link(self):
        """The dialog is available on the current reading, without a second request."""
        page = self.client.get("/koan/id/mumonkan-26").get_data(as_text=True)
        dialog = page.split('<dialog id="about-dialog"', 1)[1].split("</dialog>", 1)[0]
        self.assertIn('aria-controls="about-dialog"', page)
        self.assertIn('<form method="dialog"', dialog)
        self.assertIn('id="about-title">About Daily Koan', dialog)
        self.assertIn(f"contains {TOTAL} koans", dialog)
        self.assertIn("mailto:alvar@alvarsirlin.com", dialog)

    def test_ios_install_entries_advertise_the_versioned_180px_png(self):
        """Safari should receive the new touch icon URL from every install entry."""
        import struct

        path = "/static/apple-touch-icon-v4.png"
        for url in ("/", "/contents", "/about"):
            with self.subTest(url=url):
                self.assertIn(
                    f'rel="apple-touch-icon" sizes="180x180" href="{path}"',
                    self.client.get(url).get_data(as_text=True),
                )
        with self.client.get(path) as icon:
            self.assertEqual(icon.status_code, 200)
            self.assertEqual(icon.mimetype, "image/png")
            header = icon.get_data()[:24]
            self.assertEqual(header[:8], b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II", header[16:24]), (180, 180))

    def test_pages_link_to_served_favicon(self):
        """Both pages expose the committed icon to ordinary browser tabs."""
        for url in ("/", "/about"):
            with self.subTest(url=url):
                page = self.client.get(url).get_data(as_text=True)
                self.assertIn(
                    'rel="icon" type="image/png" href="/static/icon-192.png"', page
                )
        with self.client.get("/static/icon-192.png") as icon:
            self.assertEqual(icon.status_code, 200)
            self.assertEqual(icon.mimetype, "image/png")

    def test_home_renders_daily_and_exposes_legacy_seed(self):
        from unittest.mock import patch

        with patch.object(app_module, "daily_index", return_value=4):
            page = self.client.get("/").get_data(as_text=True)
        self.assertIn(load_koans()[4]["title"], html.unescape(page))
        self.assertIn("localStorage.setItem('dk-index', 2)", page)
        for retired in ("/api/next", "/api/mode", "In order", ">Random</button>"):
            self.assertNotIn(retired, page)
        with self.client.get("/sw.js") as worker:
            self.assertIn("daily-koan-v7", worker.get_data(as_text=True))

    def test_deep_link_does_not_change_seed_and_missing_returns_404(self):
        response = self.client.get("/koan/4")
        self.assertEqual(response.status_code, 200)
        self.assertIn(
            "Kegon's Broken Mirror", html.unescape(response.get_data(as_text=True))
        )
        self.assertEqual(get_settings()["current_index"], "2")
        self.assertEqual(self.client.get(f"/koan/{TOTAL}").status_code, 404)

    def test_numbered_contents_links_to_cases_in_source_order(self):
        """The index keeps original case numbers even when the corpus has gaps."""
        response = self.client.get("/koan/id/mumonkan-26")
        self.assertEqual(response.status_code, 200)
        reader = response.get_data(as_text=True)
        self.assertIn('href="/contents#mumonkan"', reader)
        self.assertIn(">Mumonkan 26</span>", reader)

        response = self.client.get("/contents")
        self.assertEqual(response.status_code, 200)
        page = response.get_data(as_text=True)
        for collection in ("Mumonkan", "Blue Cliff Record", "Standalone koans"):
            self.assertIn(f">{collection}</h2>", page)
        case_26 = page.index('href="/koan/id/mumonkan-26"')
        case_29 = page.index('href="/koan/id/mumonkan-29"')
        blue_cliff = page.index('<section id="blue-cliff-record"')
        standalone = page.index('<section id="standalone"')
        self.assertLess(case_26, case_29)
        self.assertLess(case_29, blue_cliff)
        self.assertLess(blue_cliff, standalone)
        self.assertIn("Case 26", page[case_26:case_29])
        self.assertIn('href="/koan/id/bcr-case-22"', page[blue_cliff:standalone])
        self.assertIn('href="/koan/id/bcr-22"', page[standalone:])
        self.assertNotIn('class="case-number"', page[standalone:])
        self.assertEqual(get_settings()["current_index"], "2")

    def test_stable_case_link_survives_an_insertion(self):
        """Adding an earlier case changes position but not the ID link's target."""
        from unittest.mock import patch

        koans = load_koans()
        target = next(koan for koan in koans if koan["id"] == "mumonkan-26")
        new_case = dict(
            target, id="mumonkan-0-test", order=0, slot=TOTAL, title="Earlier fixture"
        )
        with patch.object(app_module, "load_koans", return_value=[new_case, *koans]):
            response = self.client.get("/koan/id/mumonkan-26")
            self.assertEqual(response.status_code, 200)
            page = html.unescape(response.get_data(as_text=True))
            reading = page.split("<main ", 1)[1].split("</main>", 1)[0]
            slot = target["slot"]
            self.assertIn(f'@click="setBookmarkHere({slot})"', reading)
            self.assertIn(target["title"], reading)
            self.assertNotIn(new_case["title"], reading)
            self.assertEqual(self.client.get("/koan/id/no-such-case").status_code, 404)
        self.assertEqual(get_settings()["current_index"], "2")

    def test_pre_expansion_slots_keep_the_same_cases(self):
        """The old reader and API URLs, including Hold resumes, keep their targets."""
        expected = (
            "mumonkan-26",
            "mumonkan-29",
            "mumonkan-35",
            "mumonkan-36",
            "mumonkan-42",
            "mumonkan-43",
            "mumonkan-45",
            "bcr-22",
            "bcr-27",
            "bcr-36",
            "bcr-40",
            "chaochou-snow",
            "linji-1",
            "trad-leaking-roof",
        )
        for slot, koan_id in enumerate(expected):
            with self.subTest(slot=slot):
                koan = self.client.get(f"/api/koan/{slot}").get_json()["koan"]
                self.assertEqual(koan["id"], koan_id)
                page = self.client.get(f"/koan/{slot}?resume=1").get_data(as_text=True)
                self.assertIn(koan["title"], html.unescape(page))

    def test_next_link_follows_canonical_order_and_cites_apparatus(self):
        """Case 25 links to old slot 0; sourced notes have visible credits."""
        page = html.unescape(
            self.client.get("/koan/id/mumonkan-25").get_data(as_text=True)
        )
        self.assertIn('href="/koan/0" @click="nextKoan($event)"', page)
        self.assertIn("English paraphrase · Chinese source", page)
        self.assertIn("Taishō 48, no. 2005", page)
        self.assertIn("Commentary by Wumen Huikai · Condensed paraphrase", page)
        self.assertIn("Verse by Wumen Huikai · English paraphrase", page)
        self.assertIn("Case date: unknown.", page)
        self.assertEqual(load_koans()[0]["id"], "mumonkan-1")

    def test_blue_cliff_apparatus_and_unknown_legacy_attribution(self):
        """Verse and commentary have different authors; unknown is explicit."""
        page = html.unescape(self.client.get("/koan/id/bcr-1").get_data(as_text=True))
        self.assertIn("Commentary by Yuanwu Keqin · Condensed paraphrase", page)
        self.assertIn("Verse by Xuedou Chongxian · English paraphrase", page)
        self.assertIn("Taishō 48, no. 2003, 140a17", page)
        self.assertIn("Setting: not established.", page)
        legacy = self.client.get("/koan/id/mumonkan-36").get_data(as_text=True)
        self.assertNotIn("Wumen Huikai", legacy)
        self.assertNotIn("Ancient Era", legacy)

    def test_missing_held_navigation_renders_today_as_html(self):
        from unittest.mock import patch

        with patch.object(app_module, "daily_index", return_value=4):
            response = self.client.get(f"/koan/{TOTAL}?resume=1")
        self.assertEqual(response.status_code, 404)
        page = html.unescape(response.get_data(as_text=True))
        self.assertIn(load_koans()[4]["title"], page)
        self.assertIn("const missing = true;", page)
        self.assertEqual(get_settings()["current_index"], "2")

    def test_retired_posts_cannot_change_settings(self):
        before = get_settings()
        for endpoint in ("/api/next", "/api/mode"):
            self.assertEqual(self.client.post(endpoint).status_code, 410)
        for key in ("progression", "mode", "current_index"):
            response = self.client.post(
                "/api/settings", json={key: "held", "push_time": "07:30"}
            )
            self.assertEqual(response.status_code, 400)
        self.assertEqual(get_settings(), before)

    def test_settings_get_roundtrip(self):
        body = self.client.get("/api/settings").get_json()
        self.assertNotIn("mode", body)
        self.assertEqual(body["push_time"], "08:00")
        self.assertEqual(body["push_timezone"], "America/New_York")

    def test_settings_post_push_time(self):
        res = self.client.post("/api/settings", json={"push_time": "07:30"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(get_settings()["push_time"], "07:30")

    def test_settings_post_push_time_invalid(self):
        for bad in ("25:00", "8am", "", None):
            res = self.client.post("/api/settings", json={"push_time": bad})
            self.assertEqual(res.status_code, 400, msg=repr(bad))

    def test_settings_post_push_timezone(self):
        """0.1.8: the delivery timezone round-trips through /api/settings."""
        res = self.client.post("/api/settings", json={"push_timezone": "Europe/Madrid"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(get_settings()["push_timezone"], "Europe/Madrid")

    def test_settings_post_push_timezone_invalid(self):
        """Only a loadable IANA zone is accepted (app.valid_timezone gate).

        Note "EST" is deliberately absent: zoneinfo can load the legacy
        fixed-offset name, so it is accepted too — DST-less but functional.
        """
        for bad in ("Not/AZone", "America/Nowhere", "", None):
            res = self.client.post("/api/settings", json={"push_timezone": bad})
            self.assertEqual(res.status_code, 400, msg=repr(bad))

    def test_settings_post_cross_origin_403(self):
        res = self.client.post(
            "/api/settings",
            json={"push_time": "07:30"},
            headers={"Origin": "https://evil.example"},
        )
        self.assertEqual(res.status_code, 403)

    # --- /api/today ---

    def test_api_today_is_stateless(self):
        from unittest.mock import patch

        with patch.object(app_module, "daily_index", return_value=4):
            body = self.client.get("/api/today").get_json()
        koan = load_koans()[4]
        self.assertEqual(body, {"index": koan["slot"], "koan": koan, "total": TOTAL})
        self.assertEqual(self.client.get(f"/api/koan/{body['index']}").get_json(), body)

    # --- 0.1.7 template surface (bell toggle redesign) ---

    def test_about_link_precedes_notification_settings(self):
        """The About link is the first drawer item after its heading."""
        page = self.client.get("/").get_data(as_text=True)
        drawer = page[page.index('aria-label="Settings"') :]
        self.assertLess(
            drawer.index('href="/about"'), drawer.index(">Notifications</p>")
        )

    def test_index_has_drawer_notification_switch(self):
        """Drawer carries a proper switch, first section (user request 2026-11-17)."""
        page = html.unescape(self.client.get("/").get_data(as_text=True))
        self.assertIn('role="switch"', page)
        self.assertIn("aria-checked", page)
        self.assertIn(">Notifications</p>", page)

    def test_index_has_on_badge_and_toast(self):
        """Bell shows an explicit ON badge; feedback is an in-page toast."""
        page = html.unescape(self.client.get("/").get_data(as_text=True))
        self.assertIn("bg-gold-400", page)  # badge dot
        self.assertIn('x-show="toast"', page)  # toast element
        self.assertIn('x-text="toastMessage"', page)
        self.assertIn("showToast", page)  # Alpine method exists

    def test_index_has_no_alert_popups(self):
        """All alert() popups replaced by toasts (002 known-warnings cleanup).

        Checks `alert('` (call sites) rather than `alert(` — comments still
        reference the removed function by name, which is fine.
        """
        page = self.client.get("/").get_data(as_text=True)
        self.assertNotIn("alert('", page)

    def test_bell_aria_reflects_state_template(self):
        """aria-label is Alpine-bound, not the old static string."""
        page = self.client.get("/").get_data(as_text=True)
        self.assertNotIn('aria-label="Toggle notifications"', page)


def load_koans():
    return koan_selector.load_koans()


if __name__ == "__main__":
    unittest.main()
