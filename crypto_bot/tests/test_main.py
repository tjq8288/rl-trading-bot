import sys
import os
import unittest
from unittest.mock import MagicMock, patch

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

from main import CryptoBot
from config import Config

class TestMainLoop(unittest.TestCase):
    def setUp(self):
        # Patch dependencies
        self.patcher_loader = patch('main.DataLoader')
        self.MockLoader = self.patcher_loader.start()

        self.patcher_analyzer = patch('main.Analyzer')
        self.MockAnalyzer = self.patcher_analyzer.start()

        self.patcher_brain = patch('main.Brain')
        self.MockBrain = self.patcher_brain.start()

        self.patcher_trader = patch('main.Trader')
        self.MockTrader = self.patcher_trader.start()

        self.patcher_journal = patch('main.Journal')
        self.MockJournal = self.patcher_journal.start()

        self.patcher_reviewer = patch('main.Reviewer')
        self.MockReviewer = self.patcher_reviewer.start()

        # Initialize bot
        self.bot = CryptoBot(mode='simulate')

    def tearDown(self):
        self.patcher_loader.stop()
        self.patcher_analyzer.stop()
        self.patcher_brain.stop()
        self.patcher_trader.stop()
        self.patcher_journal.stop()
        self.patcher_reviewer.stop()

    def test_run_cycle(self):
        print("\nTesting Main Loop Cycle...")

        # Mock returns
        self.bot.loader.fetch_news.return_value = [{'title': 'News 1'}]
        self.bot.loader.fetch_historical_data.return_value = MagicMock(empty=False) # Non-empty DataFrame

        self.bot.analyzer.add_indicators.return_value = MagicMock()
        self.bot.analyzer.get_market_summary.return_value = {'close': 50000}

        self.bot.brain.analyze_market.return_value = {
            'decision': 'BUY',
            'entry': 50000,
            'stop_loss': 49000,
            'take_profit': 52000,
            'confidence': 80
        }

        self.bot.trader.execute_trade.return_value = {'id': '123', 'price': 50000}

        # Run one cycle
        self.bot.run_cycle()

        # Verify calls
        self.bot.loader.fetch_news.assert_called()
        self.bot.reviewer.review_trades.assert_called()
        self.bot.loader.fetch_historical_data.assert_called()
        self.bot.brain.analyze_market.assert_called()
        self.bot.trader.execute_trade.assert_called()
        self.bot.journal.log_trade.assert_called()

        print("Main loop cycle executed successfully.")

if __name__ == '__main__':
    unittest.main()
