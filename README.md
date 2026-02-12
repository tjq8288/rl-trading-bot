# Crypto Trading Bot

A Python-based crypto trading bot for Bybit Futures (USDT Perpetuals).
It features an LLM-based reasoning engine (using Cerebras API) and a continuous learning journal.

## Features
- **Data Collection**: Fetches OHLCV data from Bybit and News from RSS feeds.
- **Analysis**: Calculates technical indicators (RSI, MACD, BB, ATR).
- **Reasoning**: Uses Llama 3 (via Cerebras) to analyze market context and news.
- **Trading**: Supports Paper Trading (Testnet) and Live Trading.
- **Learning**: Logs trades and reflects on outcomes to improve future decisions.

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Configure Environment:
   Copy `.env.example` to `.env` and fill in your API keys.
   ```bash
   cp .env.example .env
   ```
   - `BYBIT_API_KEY`, `BYBIT_API_SECRET`: From Bybit (Testnet or Mainnet).
   - `CEREBRAS_API_KEY`: From Cerebras Cloud.

3. Run the Bot:
   ```bash
   # Paper Trading (Testnet)
   python crypto_bot/src/main.py --mode paper

   # Live Trading (BE CAREFUL)
   python crypto_bot/src/main.py --mode live

   # Simulation Mode (No API calls, just logic test)
   python crypto_bot/src/main.py --mode simulate
   ```

## Testing
Run unit tests:
```bash
python -m unittest discover crypto_bot/tests
```
