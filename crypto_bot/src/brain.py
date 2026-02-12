import json
import logging

try:
    from .config import Config
except ImportError:
    from config import Config

try:
    from cerebras.cloud.sdk import Cerebras
except ImportError:
    print("Cerebras SDK not found. Mocking for now if in test environment.")
    Cerebras = None

class Brain:
    def __init__(self):
        if Config.CEREBRAS_API_KEY:
             self.client = Cerebras(api_key=Config.CEREBRAS_API_KEY)
        else:
             self.client = None
             print("Warning: CEREBRAS_API_KEY not set. Brain will not function correctly.")

    def analyze_market(self, market_data, news_headlines, trade_history_context=""):
        """
        Analyzes market data and news to generate a trading decision.

        Args:
            market_data (dict): Technical indicators and price data.
            news_headlines (list): List of news strings.
            trade_history_context (str): Summary of past wins/losses for context.

        Returns:
            dict: Structured decision (BUY/SELL/HOLD, SL, TP, Reasoning)
        """
        if not self.client:
            return {"decision": "HOLD", "reasoning": "LLM Client not initialized."}

        # Construct Prompt
        prompt = self._construct_prompt(market_data, news_headlines, trade_history_context)

        try:
            response = self.client.chat.completions.create(
                model=Config.LLM_MODEL,
                messages=[
                    {"role": "system", "content": "You are an expert crypto trading bot. You analyze technical data and news to make high-probability trading decisions. You are conservative and risk-averse. You learn from past mistakes."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1, # Low temperature for consistent output
                max_tokens=1024
            )

            content = response.choices[0].message.content
            return self._parse_response(content)

        except Exception as e:
            print(f"Error calling LLM: {e}")
            return {"decision": "HOLD", "reasoning": f"Error: {str(e)}"}

    def _construct_prompt(self, market_data, news, history):
        news_str = "\n".join([f"- {n['title']}" for n in news[:5]])

        prompt = f"""
        Analyze the following market data and news for a potential trade.

        **Market Data (Latest):**
        - Price: {market_data.get('close')}
        - RSI: {market_data.get('rsi')}
        - MACD: {market_data.get('macd')} (Signal: {market_data.get('macd_signal')})
        - Bollinger Band Width: {market_data.get('bb_width')}
        - Trend: {market_data.get('trend')}
        - Volatility: {market_data.get('volatility')}
        - 24h Change: {market_data.get('price_change_24h')}%

        **Recent News:**
        {news_str}

        **Lessons from Past Trades (Context):**
        {history if history else "No past trade history available."}

        **Instructions:**
        1. Analyze the trend and momentum.
        2. Consider the news sentiment.
        3. Apply lessons from past trades.
        4. Decide to BUY (Long), SELL (Short), or HOLD.
        5. If entering, provide Entry, Stop Loss (SL), and Take Profit (TP) levels.
        6. Provide a confidence score (0-100).

        **Output Format:**
        Provide the response in strict JSON format:
        {{
            "decision": "BUY" | "SELL" | "HOLD",
            "entry": float or "MARKET",
            "stop_loss": float,
            "take_profit": float,
            "confidence": int,
            "reasoning": "string"
        }}
        """
        return prompt

    def _parse_response(self, content):
        try:
            # Attempt to find JSON in content (in case of extra text)
            start = content.find('{')
            end = content.rfind('}') + 1
            if start != -1 and end != -1:
                json_str = content[start:end]
                return json.loads(json_str)
            else:
                return {"decision": "HOLD", "reasoning": "Failed to parse JSON", "raw": content}
        except json.JSONDecodeError:
             return {"decision": "HOLD", "reasoning": "Invalid JSON", "raw": content}

    def reflect_on_trade(self, trade_result):
        """
        Asks the LLM to analyze a completed trade.
        """
        if not self.client:
            return "No Client"

        prompt = f"""
        Analyze this completed trade:
        - Type: {trade_result['type']}
        - Entry: {trade_result['entry']}
        - Exit: {trade_result['exit']}
        - Profit: {trade_result['profit']} ({trade_result['profit_percent']}%)
        - Reason for Entry: {trade_result['reasoning']}
        - Market Context at Entry: {trade_result['market_context']}

        Why did this trade {'succeed' if trade_result['profit'] > 0 else 'fail'}?
        What is the key lesson for future trades?

        Output a short "Lesson Learned" string (max 2 sentences).
        """

        try:
             response = self.client.chat.completions.create(
                model=Config.LLM_MODEL,
                messages=[
                    {"role": "system", "content": "You are a trading coach analyzing past performance."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3
            )
             return response.choices[0].message.content.strip()
        except Exception as e:
            return f"Error reflecting: {e}"
