import sys
import os
import unittest
from unittest.mock import MagicMock, patch

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

from telegram_bot import TelegramBot
from config import Config

class TestTelegramBot(unittest.TestCase):
    def setUp(self):
        # Mock Config
        self.patcher_config = patch('telegram_bot.Config')
        self.MockConfig = self.patcher_config.start()
        self.MockConfig.TELEGRAM_BOT_TOKEN = "dummy_token"
        self.MockConfig.TELEGRAM_CHAT_ID = "dummy_chat_id"

        self.bot = TelegramBot()

    def tearDown(self):
        self.patcher_config.stop()

    def test_send_message_requests(self):
        print("\nTesting Telegram Message (Requests)...")
        with patch('requests.post') as mock_post:
            self.bot.send_message("Hello World")
            mock_post.assert_called_once()
            args, kwargs = mock_post.call_args
            self.assertIn("dummy_token", args[0])
            self.assertEqual(kwargs['json']['text'], "Hello World")
            print("Message sent via requests mock.")

    def test_notify_trade(self):
        print("\nTesting Trade Notification...")
        with patch('requests.post') as mock_post:
            self.bot.notify_trade("BTC/USDT", "buy", 50000, 49000, 52000, "Bullish")
            args, kwargs = mock_post.call_args
            text = kwargs['json']['text']
            self.assertIn("BTC/USDT", text)
            self.assertIn("Bullish", text)
            print("Trade notification verified.")

if __name__ == '__main__':
    unittest.main()
