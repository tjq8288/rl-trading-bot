import sys
import os
import unittest
import pandas as pd
import numpy as np
from unittest.mock import MagicMock, patch

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../src'))

try:
    from train import train
except ImportError:
    from crypto_bot.src.train import train
from config import Config

class TestTrainingPipeline(unittest.TestCase):
    def setUp(self):
        # Create dummy data for loader (needs to be large enough for train/val split and PPO rollout)
        # PPO default n_steps is 2048. So we need at least 2048 steps.
        dates = pd.date_range(start='2024-01-01', periods=3000, freq='1h')
        self.dummy_df = pd.DataFrame({
            'open': np.random.rand(3000) * 100,
            'high': np.random.rand(3000) * 110,
            'low': np.random.rand(3000) * 90,
            'close': np.random.rand(3000) * 100,
            'volume': np.random.rand(3000) * 1000
        }, index=dates)

        # Patch DataLoader
        self.patcher_loader = patch('train.DataLoader')
        self.MockLoader = self.patcher_loader.start()
        self.MockLoader.return_value.load_data.return_value = self.dummy_df
        self.MockLoader.return_value.fetch_historical_data.return_value = self.dummy_df

        # Patch Config for shorter training
        self.original_timesteps = Config.RL_TIMESTEPS
        Config.RL_TIMESTEPS = 1000
        Config.RL_LOG_DIR = "test_logs"

    def tearDown(self):
        self.patcher_loader.stop()
        Config.RL_TIMESTEPS = self.original_timesteps
        if os.path.exists("final_model.zip"):
            os.remove("final_model.zip")
        # Cleanup logs?

    def test_train_function(self):
        print("\nTesting Training Pipeline...")
        # Just run train for small steps to see if it crashes
        try:
            train(timesteps=100)
            self.assertTrue(os.path.exists("final_model.zip"))
            print("Training finished and model saved.")
        except Exception as e:
            self.fail(f"Training failed with error: {e}")

if __name__ == '__main__':
    unittest.main()
