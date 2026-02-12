import sys
import os
import unittest
from unittest.mock import MagicMock, patch
import pandas as pd
from datetime import datetime

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

try:
    from data_loader import DataLoader
except ImportError:
    # If running from root without package context
    from crypto_bot.src.data_loader import DataLoader
from config import Config

class TestDataLoader(unittest.TestCase):
    def setUp(self):
        # Mock ccxt before initializing DataLoader
        with patch('ccxt.bybit') as MockExchange:
            self.mock_exchange = MockExchange.return_value
            self.loader = DataLoader()
            # Replace the exchange instance with our mock
            self.loader.exchange = self.mock_exchange

        # Ensure data dir exists
        if not os.path.exists(Config.DATA_DIR):
            os.makedirs(Config.DATA_DIR)

    def test_fetch_news(self):
        print("\nTesting News Fetching...")
        # This uses real network call, which we verified works
        news = self.loader.fetch_news()
        self.assertIsInstance(news, list)
        if len(news) > 0:
            print(f"Fetched {len(news)} news items.")
            print(f"Sample: {news[0]['title']}")
            self.assertIn('title', news[0])

    def test_fetch_historical_data_logic(self):
        print("\nTesting Historical Data Logic (Mocked)...")
        symbol = "BTC/USDT"

        # Mock fetch_ohlcv response
        # [timestamp, open, high, low, close, volume]
        now = int(datetime.now().timestamp() * 1000)
        mock_ohlcv = [
            [now - 60000*2, 50000, 50100, 49900, 50050, 1.5],
            [now - 60000, 50050, 50200, 50000, 50150, 2.0],
            [now, 50150, 50300, 50100, 50250, 1.8]
        ]

        # Configure mock to return data first, then empty list to break loop
        self.mock_exchange.fetch_ohlcv.side_effect = [mock_ohlcv, []]
        self.mock_exchange.rateLimit = 100 # ms
        self.mock_exchange.parse8601.return_value = now - 100000

        df = self.loader.fetch_historical_data(symbol, "1m", days=1)

        self.assertFalse(df.empty)
        self.assertEqual(len(df), 3)
        self.assertEqual(df.iloc[0]['close'], 50050)
        print(f"Mocked data fetched: {len(df)} rows")

        # Check if file exists
        filename = f"{symbol.replace('/', '_')}_1m.csv"
        filepath = os.path.join(Config.DATA_DIR, filename)
        self.assertTrue(os.path.exists(filepath))

if __name__ == '__main__':
    unittest.main()
