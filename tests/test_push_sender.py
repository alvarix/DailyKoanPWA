"""Test the fixed notification contract without sending a push."""

import unittest
from unittest.mock import patch

import push_sender
from push_sender import build_payload


class TestDeliveryGate(unittest.TestCase):
    """Exercise repeated sender runs without sending or touching the database."""

    def test_zero_acceptances_retry_then_mixed_success_dedupes(self):
        settings = {"push_time": "00:00", "push_timezone": "UTC", "last_push_date": ""}
        subscriptions = [("first",), ("second",), ("third",)]

        def record_date(*, date):
            settings["last_push_date"] = date

        with (
            patch.object(push_sender, "VAPID_PRIVATE_PATH", __file__),
            patch.object(push_sender, "ensure_settings"),
            patch.object(
                push_sender, "get_settings", side_effect=lambda: dict(settings)
            ),
            patch.object(
                push_sender,
                "get_subscriptions",
                side_effect=[subscriptions, [subscriptions[0], subscriptions[2]]],
            ),
            patch.object(push_sender, "remove_subscription") as remove,
            patch.object(push_sender, "mark_pushed", side_effect=record_date) as mark,
            patch.object(
                push_sender, "traced_send", side_effect=[None, False, None, True, None]
            ) as send,
        ):
            push_sender.main()  # all failed or gone: don't consume the day
            self.assertEqual(settings["last_push_date"], "")
            mark.assert_not_called()
            remove.assert_called_once_with("second")
            push_sender.main()  # one accepted: consume the day to avoid duplicates
            self.assertNotEqual(settings["last_push_date"], "")
            mark.assert_called_once()
            push_sender.main()  # same-day run must not send again
            self.assertEqual(send.call_count, 5)

    def test_no_subscriptions_does_not_consume_day(self):
        settings = {"push_time": "00:00", "push_timezone": "UTC", "last_push_date": ""}
        with (
            patch.object(push_sender, "VAPID_PRIVATE_PATH", __file__),
            patch.object(push_sender, "ensure_settings"),
            patch.object(push_sender, "get_settings", return_value=settings),
            patch.object(push_sender, "get_subscriptions", return_value=[]),
            patch.object(push_sender, "mark_pushed") as mark,
        ):
            push_sender.main()
            mark.assert_not_called()


class TestNudge(unittest.TestCase):
    def test_trigger_has_public_daily_title_and_text(self):
        self.assertEqual(
            build_payload("Today’s text", "Today’s case"),
            {
                "body": "Your koan awaits.",
                "dailyBody": "Today’s text",
                "dailyTitle": "Today’s case",
                "icon": "/static/icon-192.png",
                "badge": "/static/badge-72-v2.png",
                "data": {"url": "/"},
            },
        )
