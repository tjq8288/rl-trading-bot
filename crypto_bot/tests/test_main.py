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

        self.patcher_rl = patch('main.RLTrader')
        self.MockRL = self.patcher_rl.start()

        self.patcher_trader = patch('main.Trader')
        self.MockTrader = self.patcher_trader.start()

        self.patcher_journal = patch('main.Journal')
        self.MockJournal = self.patcher_journal.start()

        self.patcher_telegram = patch('main.TelegramBot')
        self.MockTelegram = self.patcher_telegram.start()

        # Initialize bot
        self.bot = CryptoBot(mode='simulate')

        # Setup specific mocks
        self.bot.loader = self.MockLoader.return_value
        self.bot.rl_agent = self.MockRL.return_value
        self.bot.trader = self.MockTrader.return_value
        self.bot.journal = self.MockJournal.return_value
        self.bot.telegram = self.MockTelegram.return_value

    def tearDown(self):
        self.patcher_loader.stop()
        self.patcher_rl.stop()
        self.patcher_trader.stop()
        self.patcher_journal.stop()
        self.patcher_telegram.stop()

    def test_run_cycle(self):
        print("\nTesting Main Loop Cycle (RL)...")

        # Mock Data
        mock_df = MagicMock()
        mock_df.__len__.return_value = 300

        # Mock iloc[-1]['close']
        row_mock = MagicMock()
        row_mock.__getitem__.side_effect = lambda k: 50000 if k == 'close' else 0
        mock_df.iloc.__getitem__.return_value = row_mock

        self.bot.loader.fetch_historical_data.return_value = mock_df

        # Mock RL Action (1 = LONG)
        self.bot.rl_agent.get_action.return_value = 1

        # Mock Trader
        self.bot.trader.positions = {}
        self.bot.trader.execute_trade.return_value = {'id': '123', 'price': 50000}

        # Run one cycle
        self.bot.run_cycle()

        # Verify calls
        self.bot.loader.fetch_historical_data.assert_called()
        self.bot.rl_agent.get_action.assert_called()
        self.bot.trader.execute_trade.assert_called()

        # Check execution details
        # execute_trade(symbol, decision)
        args, kwargs = self.bot.trader.execute_trade.call_args
        self.assertEqual(args[1]['decision'], 'BUY')
        self.assertEqual(args[1]['confidence'], 100)

        self.bot.telegram.notify_trade.assert_called()
        self.bot.journal.log_trade.assert_called()

        print("Main loop cycle (RL) executed successfully.")

if __name__ == '__main__':
    unittest.main()
