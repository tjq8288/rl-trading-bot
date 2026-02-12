import sys
import os
import unittest
import sqlite3
import json
from unittest.mock import MagicMock

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

from journal import Journal
from reviewer import Reviewer
from config import Config

class TestJournal(unittest.TestCase):
    def setUp(self):
        # Use temporary file DB for testing
        self.original_db_path = Config.DB_PATH
        self.test_db_path = "test_journal.db"
        Config.DB_PATH = self.test_db_path
        if os.path.exists(self.test_db_path):
            os.remove(self.test_db_path)
        self.journal = Journal()

    def tearDown(self):
        Config.DB_PATH = self.original_db_path
        if os.path.exists(self.test_db_path):
            os.remove(self.test_db_path)

    def test_log_and_update_trade(self):
        print("\nTesting Journal Operations...")
        trade_data = {
            'symbol': 'BTC/USDT',
            'side': 'buy',
            'entry_price': 50000,
            'stop_loss': 49000,
            'take_profit': 52000,
            'entry_time': '2024-01-01 12:00:00',
            'market_context': {'rsi': 30},
            'reasoning': 'Oversold'
        }

        trade_id = self.journal.log_trade(trade_data)
        self.assertIsNotNone(trade_id)
        print(f"Logged trade ID: {trade_id}")

        # Update exit
        exit_data = {
            'exit_price': 51000,
            'exit_time': '2024-01-01 13:00:00',
            'profit': 1000
        }
        self.journal.update_trade_exit(trade_id, exit_data)

        # Verify
        conn = sqlite3.connect(Config.DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT profit, exit_price FROM trades WHERE id=?", (trade_id,))
        row = cursor.fetchone()
        conn.close()

        self.assertEqual(row[0], 1000)
        self.assertEqual(row[1], 51000)
        print("Updated trade exit successfully.")

    def test_reviewer(self):
        print("\nTesting Reviewer Logic...")
        # Add a closed trade without reflection
        trade_data = {
            'symbol': 'ETH/USDT',
            'side': 'sell',
            'entry_price': 3000,
            'stop_loss': 3100,
            'take_profit': 2800,
            'entry_time': '2024-01-02 10:00:00',
            'market_context': {'rsi': 70},
            'reasoning': 'Overbought'
        }
        trade_id = self.journal.log_trade(trade_data)
        self.journal.update_trade_exit(trade_id, {'exit_price': 2900, 'exit_time': '2024-01-02 11:00:00', 'profit': 100})

        # Mock Brain
        mock_brain = MagicMock()
        mock_brain.reflect_on_trade.return_value = "Good short entry on resistance."

        reviewer = Reviewer(mock_brain, self.journal)
        reviewer.review_trades()

        # Verify reflection stored
        conn = sqlite3.connect(Config.DB_PATH)
        cursor = conn.cursor()
        cursor.execute("SELECT reflection FROM trades WHERE id=?", (trade_id,))
        row = cursor.fetchone()
        conn.close()

        self.assertEqual(row[0], "Good short entry on resistance.")
        print("Reviewer successfully updated reflection.")

if __name__ == '__main__':
    unittest.main()
