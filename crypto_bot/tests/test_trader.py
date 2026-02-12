import sys
import os
import unittest
from unittest.mock import MagicMock, patch

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

from trader import Trader
from config import Config

class TestTrader(unittest.TestCase):
    def setUp(self):
        # Simulation Mode
        self.sim_trader = Trader(simulation_mode=True)

        # Real Trader (Mocked)
        self.mock_exchange = MagicMock()
        self.mock_exchange.fetch_balance.return_value = {'USDT': {'free': 1000}}
        self.mock_exchange.fetch_ticker.return_value = {'last': 50000}
        self.real_trader = Trader(exchange=self.mock_exchange, simulation_mode=False)

    def test_calculate_position_size(self):
        print("\nTesting Position Sizing...")
        # Config.RISK_PER_TRADE = 0.02
        # Mock balance 1000 -> Risk $20
        # Entry 50000, SL 49000 (diff 1000)
        # Size = 20 / 1000 = 0.02 BTC
        # Value = 0.02 * 50000 = 1000. Leverage = 1x. OK.

        amount = self.real_trader.calculate_position_size("BTC/USDT", 50000, 49000)
        self.assertAlmostEqual(amount, 0.02)
        print(f"Calculated amount: {amount}")

        # Test Leverage Cap (Leverage 5x -> Max 5000)
        # Entry 50000, SL 49900 (diff 100)
        # Risk $20 / 100 = 0.2 BTC
        # Value = 0.2 * 50000 = 10000 (10x Leverage) -> Should be capped to 5x (5000)
        # Max Amount = 5000 / 50000 = 0.1 BTC

        amount_capped = self.real_trader.calculate_position_size("BTC/USDT", 50000, 49900)
        self.assertAlmostEqual(amount_capped, 0.1)
        print(f"Capped amount: {amount_capped}")

    def test_execute_trade_simulation(self):
        print("\nTesting Simulation Execution...")
        decision = {
            "decision": "BUY",
            "entry": 50000,
            "stop_loss": 49000,
            "take_profit": 52000,
            "confidence": 80
        }
        order = self.sim_trader.execute_trade("BTC/USDT", decision)
        self.assertIsNotNone(order)
        self.assertEqual(order['status'], 'open')
        print(f"Simulated order: {order}")

    def test_execute_trade_real(self):
        print("\nTesting Real Execution (Mocked)...")
        decision = {
            "decision": "SELL",
            "entry": 50000,
            "stop_loss": 51000,
            "take_profit": 48000,
            "confidence": 90
        }

        self.real_trader.execute_trade("BTC/USDT", decision)

        # Verify calls
        self.mock_exchange.set_leverage.assert_called()
        self.mock_exchange.create_limit_order.assert_called()
        print("Real execution calls verified.")

if __name__ == '__main__':
    unittest.main()
