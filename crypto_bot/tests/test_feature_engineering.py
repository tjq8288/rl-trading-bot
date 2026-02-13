import sys
import os
import unittest
import pandas as pd
import numpy as np

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

from feature_engineering import FeatureEngineer

class TestFeatureEngineer(unittest.TestCase):
    def setUp(self):
        self.fe = FeatureEngineer()
        # Create dummy OHLCV data
        dates = pd.date_range(start='2024-01-01', periods=300, freq='1D')
        self.df = pd.DataFrame({
            'open': np.random.rand(300) * 100,
            'high': np.random.rand(300) * 110,
            'low': np.random.rand(300) * 90,
            'close': np.random.rand(300) * 100,
            'volume': np.random.rand(300) * 1000,
            'fundingRate': np.random.rand(300) * 0.0001,
            'openInterest': np.random.rand(300) * 1000000
        }, index=dates)

    def test_add_technical_indicators(self):
        print("\nTesting Technical Indicators Feature Engineering...")
        df_feat = self.fe.add_technical_indicators(self.df.copy())

        expected_cols = [
            'macd', 'macd_signal', 'macd_diff',
            'ema_12', 'ema_26', 'ema_50', 'ema_200',
            'adx', 'rsi', 'stoch_k', 'stoch_d',
            'bb_high', 'bb_low', 'bb_width', 'bb_pband',
            'atr', 'obv', 'cmf', 'log_ret', 'dist_ema_50',
            'funding_rate_ma', 'oi_pct_change', 'oi_vol_ratio'
        ]

        for col in expected_cols:
            self.assertIn(col, df_feat.columns)

        # Check for NaNs (dropna called)
        self.assertFalse(df_feat.isnull().values.any())

        print(f"Features added successfully. Shape: {df_feat.shape}")

if __name__ == '__main__':
    unittest.main()
