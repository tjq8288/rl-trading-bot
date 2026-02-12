# Crypto RL Trading Bot

A Python-based crypto trading bot powered by **Reinforcement Learning (PPO)**.
It learns optimal trading strategies from historical data using a custom OpenAI Gym environment.

## Architecture
- **Environment**: Custom `TradingEnv` (Gymnasium) simulating Bybit Futures execution (Fees, Leverage, Slippage).
- **Agent**: **PPO (Proximal Policy Optimization)** from `stable-baselines3`.
- **Observation**: 20+ Technical Indicators (MACD, RSI, Bollinger Bands, ATR, OBV) + Position State.
- **Reward**: Log Returns of Net Worth (Compounding Growth).
- **Execution**: Paper/Live Trading via Bybit API.
- **Monitoring**: Telegram Alerts + Web Dashboard (FastAPI/Streamlit).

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
   - `BYBIT_API_KEY`, `BYBIT_API_SECRET`: Required for data fetching and trading.
   - `TELEGRAM_BOT_TOKEN`: Optional for alerts.

3. Train the Model:
   The bot needs a trained model to run.
   ```bash
   # Train on historical data (default 100k steps)
   python crypto_bot/src/train.py --timesteps 100000
   ```
   This will save the model to `final_model.zip`.

4. Run the Bot & Dashboard:
   ```bash
   chmod +x start_all.sh
   ./start_all.sh
   ```
   - **Dashboard**: http://localhost:8501
   - **API**: http://localhost:8000

## Components
- `crypto_bot/src/train.py`: Training script.
- `crypto_bot/src/rl_trader.py`: Inference engine using the trained model.
- `crypto_bot/src/envs/trading_env.py`: RL Environment logic.
- `crypto_bot/src/feature_engineering.py`: Indicator calculation.

## Testing
Run unit tests:
```bash
python -m unittest discover crypto_bot/tests
```
