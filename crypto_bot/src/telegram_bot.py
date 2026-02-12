import asyncio
import logging
from telegram import Bot

try:
    from .config import Config
except ImportError:
    from config import Config

try:
    # Check if we are in an event loop (e.g., inside another async function or Jupyter)
    # python-telegram-bot's Bot class methods are awaitable.
    # We will wrap it in a class that handles sync/async bridging if necessary,
    # or just provide async methods.
    pass
except ImportError:
    pass

class TelegramBot:
    def __init__(self):
        self.token = Config.TELEGRAM_BOT_TOKEN
        self.chat_id = Config.TELEGRAM_CHAT_ID
        self.bot = None

        if self.token:
            self.bot = Bot(token=self.token)
        else:
            logging.warning("Telegram Bot Token not set. Notifications disabled.")

    async def send_message_async(self, message):
        """
        Sends a message asynchronously.
        """
        if not self.bot or not self.chat_id:
            return

        try:
            await self.bot.send_message(chat_id=self.chat_id, text=message)
        except Exception as e:
            logging.error(f"Failed to send Telegram message: {e}")

    def send_message_requests(self, message):
        """
        Fallback using requests library (Synchronous)
        """
        if not self.token or not self.chat_id:
            return

        import requests
        url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": message,
            "parse_mode": "Markdown"
        }
        try:
            requests.post(url, json=payload, timeout=5)
        except Exception as e:
            logging.error(f"Failed to send Telegram message via requests: {e}")

    def send_message(self, message):
        """
        Synchronous wrapper. Defaults to `requests` for reliability in sync environments.
        """
        self.send_message_requests(message)

    def notify_trade(self, symbol, side, price, sl, tp, reason):
        msg = (
            f"🚀 **Trade Executed**\n"
            f"Symbol: {symbol}\n"
            f"Side: {side.upper()}\n"
            f"Price: {price}\n"
            f"SL: {sl} | TP: {tp}\n\n"
            f"💡 Reasoning: {reason}"
        )
        self.send_message(msg)

    def notify_error(self, context, error):
        msg = f"⚠️ **Error in {context}**\n{str(error)}"
        self.send_message(msg)

    def notify_status(self, status):
        msg = f"ℹ️ **Bot Status**: {status}"
        self.send_message(msg)
