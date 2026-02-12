import sys
import os
import unittest
import json
from unittest.mock import MagicMock, patch

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), '../src'))

from brain import Brain
from config import Config

class TestBrain(unittest.TestCase):
    def setUp(self):
        # Mock Cerebras API key to avoid "Warning: CEREBRAS_API_KEY not set" if possible
        # but config is imported at top level.
        # We can mock the client in Brain.

        # Patch Cerebras client creation
        with patch('brain.Cerebras') as MockCerebras:
            self.mock_client = MockCerebras.return_value
            # Set up mock response structure
            self.mock_response = MagicMock()
            self.mock_response.choices = [MagicMock()]
            self.mock_response.choices[0].message.content = json.dumps({
                "decision": "BUY",
                "entry": 50000,
                "stop_loss": 49000,
                "take_profit": 52000,
                "confidence": 85,
                "reasoning": "Strong uptrend and positive news."
            })
            self.mock_client.chat.completions.create.return_value = self.mock_response

            # Initialize Brain (it will use the mock client because we patched Cerebras)
            # However, Config.CEREBRAS_API_KEY needs to be set for Brain to init client.
            with patch.object(Config, 'CEREBRAS_API_KEY', 'dummy_key'):
                 self.brain = Brain()
                 self.brain.client = self.mock_client # Ensure it uses our mock instance

    def test_analyze_market(self):
        print("\nTesting Market Analysis (Mocked)...")
        market_data = {
            'close': 50000,
            'rsi': 65,
            'macd': 100,
            'macd_signal': 80,
            'bb_width': 2.5,
            'trend': 'Bullish',
            'volatility': 'Medium',
            'price_change_24h': 2.5
        }
        news = [{'title': 'Bitcoin hits new high'}, {'title': 'Regulations improving'}]

        decision = self.brain.analyze_market(market_data, news)

        self.assertIsInstance(decision, dict)
        self.assertEqual(decision['decision'], 'BUY')
        self.assertEqual(decision['confidence'], 85)
        print(f"Decision: {decision}")

    def test_reflect_on_trade(self):
        print("\nTesting Trade Reflection (Mocked)...")

        # Mock response for reflection (string, not JSON)
        self.mock_response.choices[0].message.content = "The trade was successful because of strong momentum. Lesson: Check volume confirmation."

        trade_result = {
            'type': 'LONG',
            'entry': 50000,
            'exit': 51000,
            'profit': 1000,
            'profit_percent': 2.0,
            'reasoning': "Uptrend",
            'market_context': "RSI 60"
        }

        lesson = self.brain.reflect_on_trade(trade_result)
        self.assertIsInstance(lesson, str)
        self.assertIn("Lesson", lesson)
        print(f"Lesson: {lesson}")

    def test_json_parsing_resilience(self):
        print("\nTesting JSON Parsing Resilience...")
        # Simulate LLM output with extra text
        raw_content = "Here is the decision:\n```json\n{\"decision\": \"SELL\", \"entry\": 50000, \"stop_loss\": 51000, \"take_profit\": 48000, \"confidence\": 70, \"reasoning\": \"Overbought\"}\n```"
        parsed = self.brain._parse_response(raw_content)
        self.assertEqual(parsed['decision'], 'SELL')
        print("Successfully parsed embedded JSON.")

if __name__ == '__main__':
    unittest.main()
