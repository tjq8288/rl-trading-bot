import sys
import os
import unittest
import pandas as pd
import numpy as np

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

from analyzer import Analyzer

class TestAnalyzer(unittest.TestCase):
    def setUp(self):
        self.analyzer = Analyzer()
        # Create dummy OHLCV data
        dates = pd.date_range(start='2024-01-01', periods=100, freq='1D')
        self.df = pd.DataFrame({
            'open': np.random.rand(100) * 100,
            'high': np.random.rand(100) * 110,
            'low': np.random.rand(100) * 90,
            'close': np.random.rand(100) * 100,
            'volume': np.random.rand(100) * 1000
        }, index=dates)

    def test_add_indicators(self):
        print("\nTesting Technical Indicators...")
        df_analyzed = self.analyzer.add_indicators(self.df.copy())

        self.assertIn('rsi', df_analyzed.columns)
        self.assertIn('macd', df_analyzed.columns)
        self.assertIn('bb_width', df_analyzed.columns)
        self.assertIn('atr', df_analyzed.columns)
        self.assertIn('sma_50', df_analyzed.columns)

        # Check values are not all NaN (after sufficient data points)
        self.assertFalse(df_analyzed['rsi'].iloc[-1] == np.nan)
        print("Indicators added successfully.")

    def test_market_summary(self):
        print("\nTesting Market Summary...")
        df_analyzed = self.analyzer.add_indicators(self.df.copy())
        summary = self.analyzer.get_market_summary(df_analyzed)

        self.assertIsInstance(summary, dict)
        self.assertIn('trend', summary)
        self.assertIn('volatility', summary)
        print(f"Summary: {summary}")

if __name__ == '__main__':
    unittest.main()
