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
   - `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`: For notifications (Optional).

3. Run the Bot & Dashboard:
   Use the helper script to start the Backend, Frontend, and Bot together:
   ```bash
   chmod +x start_all.sh
   ./start_all.sh
   ```

   Or run components individually:
   ```bash
   # 1. Start Backend API
   uvicorn dashboard.backend.main:app --reload

   # 2. Start Frontend Dashboard
   streamlit run dashboard/frontend/app.py

   # 3. Start Bot
   python crypto_bot/src/main.py --mode paper
   ```

   - **Dashboard**: http://localhost:8501
   - **API Docs**: http://localhost:8000/docs

## Testing
Run unit tests:
```bash
python -m unittest discover crypto_bot/tests
```
