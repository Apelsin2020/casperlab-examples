import json
import unittest
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import Mock, patch

from examples.monitor import alerts
from examples.power import power
from examples.telegram import Telegram, TelegramError, reply


class Examples(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        self.message = {"chat": {"type": "private", "id": 12}, "from": {"id": 12}, "text": "/balance"}

    def test_expiry_and_balance(self):
        self.client.account.balance.return_value = Decimal("499.99")
        self.client.services.list.return_value = [
            {"id": 1, "expires_at": "2026-12-08T03:00:00+03:00"},
            {"id": 2, "expires_at": "2026-12-08T00:00:01Z"},
            {"id": 3, "expires_at": None},
        ]
        messages = alerts(self.client, Decimal("500"), 7, self.now)
        self.assertEqual(len(messages), 2)
        self.assertIn("#1", messages[1])

    def test_threshold_equality_and_scopes(self):
        self.client.account.balance.return_value = Decimal("500")
        self.assertEqual(alerts(self.client, Decimal("500"), None, self.now), [])
        self.client.services.list.assert_not_called()

    def test_private_owner_only(self):
        for msg in [{}, {"from": {"id": 1}}, {"chat": {"id": 12, "type": "group"}},
                    {"chat": {"type": "private", "id": 13}}]:
            self.assertIsNone(reply(self.client, {**self.message, **msg} if msg else {}, 12))
        self.assertEqual(self.client.mock_calls, [])

    def test_chat_cannot_restart(self):
        reply(self.client, dict(self.message, text="/restart 1"), 12)
        self.assertEqual(self.client.mock_calls, [])

    def test_bot_limits_output(self):
        self.client.vps.list.return_value = [{"id": 42, "status": "running", "name": "hidden", "ip_address": "private"}]
        text = reply(self.client, dict(self.message, text="/vps"), 12)
        self.assertEqual(text, "VPS: 1\n#42  running")

    @patch.dict("os.environ", TELEGRAM_BOT_TOKEN="12:fake", TELEGRAM_OWNER_ID="12")
    @patch("examples.telegram.HTTPSConnection")
    def test_telegram(self, factory):
        response = factory.return_value.getresponse.return_value
        response.read.return_value = b'{"ok":true,"result":{}}'
        response.status = 200
        bot = Telegram()
        bot.send("demo")
        request = factory.return_value.request.call_args.args
        self.assertEqual(json.loads(request[2]), {"chat_id": 12, "text": "demo"})
        response.status = 403
        with self.assertRaises(TelegramError) as error:
            bot.send("demo")
        self.assertNotIn("fake", str(error.exception))

    def test_no_power_by_default(self):
        self.client.vps.live.return_value = {"available": True, "status": "running"}
        power(self.client, 1, "restart")
        power(self.client, 1, "start", True)
        self.client.vps.restart.assert_not_called()
        self.client.vps.start.assert_not_called()
        power(self.client, 1, "restart", True)
        self.client.vps.restart.assert_called_once_with(1)

    def test_unavailable(self):
        self.client.vps.live.return_value = {"available": False}
        with self.assertRaises(ValueError):
            power(self.client, 1, "stop", True)
        self.client.vps.stop.assert_not_called()
