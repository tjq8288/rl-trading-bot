import sys
import os
import unittest
import pandas as pd
import numpy as np
import gymnasium as gym

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

try:
    from envs.trading_env import TradingEnv
except ImportError:
    from crypto_bot.src.envs.trading_env import TradingEnv

class TestTradingEnv(unittest.TestCase):
    def setUp(self):
        # Create Dummy OHLCV + Features
        dates = pd.date_range(start='2024-01-01', periods=100, freq='1D')
        self.df = pd.DataFrame({
            'open': np.random.rand(100) * 100,
            'high': np.random.rand(100) * 110,
            'low': np.random.rand(100) * 90,
            'close': np.random.rand(100) * 100,
            'volume': np.random.rand(100) * 1000,
            'rsi': np.random.rand(100) * 100, # Feature
            'macd': np.random.rand(100) * 5,  # Feature
        }, index=dates)

        self.env = TradingEnv(self.df, initial_balance=10000, leverage=1) # 1x Leverage for easier calculation

    def test_env_initialization(self):
        print("\nTesting Env Init...")
        self.assertIsInstance(self.env.action_space, gym.spaces.Discrete)
        self.assertIsInstance(self.env.observation_space, gym.spaces.Box)

        obs, info = self.env.reset()
        self.assertEqual(obs.shape, self.env.observation_space.shape)
        self.assertEqual(self.env.balance, 10000)

    def test_step_execution(self):
        print("\nTesting Step Execution...")
        obs, info = self.env.reset()

        # Action 1: Buy
        next_obs, reward, terminated, truncated, info = self.env.step(1)

        self.assertFalse(terminated)
        self.assertIsNotNone(self.env.position)
        self.assertEqual(self.env.position['side'], 'long')
        print(f"Step 1 Reward: {reward}")

        # Action 2: Sell (Close Long, Open Short)
        next_obs, reward, terminated, truncated, info = self.env.step(2)

        self.assertEqual(self.env.position['side'], 'short')
        print(f"Step 2 Reward: {reward}")

        # Action 0: Close (To Cash)
        next_obs, reward, terminated, truncated, info = self.env.step(0)

        self.assertIsNone(self.env.position)
        print(f"Step 3 Reward: {reward}")

    def test_bankruptcy(self):
        print("\nTesting Bankruptcy...")
        self.env.balance = 100
        self.env.net_worth = 100
        obs, reward, terminated, truncated, info = self.env.step(1) # Try to buy with low balance

        # Force huge loss manually? Hard with random data.
        # Just check if condition triggers.
        # If net worth < 10% (1000), should terminate.

        self.env.net_worth = 500 # Below 1000
        # Trigger next step check
        obs, reward, terminated, truncated, info = self.env.step(0)

        self.assertTrue(terminated)
        self.assertEqual(reward, -100)
        print("Bankruptcy Triggered.")

if __name__ == '__main__':
    unittest.main()
