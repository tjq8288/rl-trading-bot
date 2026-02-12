import pandas as pd
import numpy as np
import os
import argparse
import logging
from stable_baselines3 import PPO
from stable_baselines3.common.vec_env import DummyVecEnv, SubprocVecEnv
from stable_baselines3.common.callbacks import EvalCallback
from stable_baselines3.common.monitor import Monitor

try:
    from .config import Config
    from .data_loader import DataLoader
    from .feature_engineering import FeatureEngineer
    from .envs.trading_env import TradingEnv
except ImportError:
    try:
        from config import Config
        from data_loader import DataLoader
        from feature_engineering import FeatureEngineer
        from envs.trading_env import TradingEnv
    except ImportError:
        # Fallback for running from root
        from crypto_bot.src.config import Config
        from crypto_bot.src.data_loader import DataLoader
        from crypto_bot.src.feature_engineering import FeatureEngineer
        from crypto_bot.src.envs.trading_env import TradingEnv

def train(timesteps=None):
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(message)s')

    # 1. Load & Prepare Data
    logging.info("Loading Data...")
    loader = DataLoader()

    # For training, we might want to aggregate multiple symbols or train on one major pair (BTC).
    # Let's train on BTC/USDT 1h for stability first.
    # In a full production, we would concatenate data from multiple coins to generalize.

    symbol = "BTC/USDT"
    timeframe = "1h"

    # Try to load existing data or fetch
    try:
        df = loader.load_data(symbol, timeframe)
    except Exception:
        df = loader.fetch_historical_data(symbol, timeframe, days=365)

    if df.empty:
        logging.error("No data found.")
        return

    # 2. Feature Engineering
    logging.info("Engineering Features...")
    fe = FeatureEngineer()
    df = fe.add_technical_indicators(df)

    # Split Train/Test
    split_idx = int(len(df) * 0.8)
    train_df = df.iloc[:split_idx]
    val_df = df.iloc[split_idx:]

    logging.info(f"Train Size: {len(train_df)}, Val Size: {len(val_df)}")

    # 3. Create Environments
    # We use DummyVecEnv for simplicity, SubprocVecEnv for parallelization if needed.

    train_env = DummyVecEnv([lambda: Monitor(TradingEnv(train_df, initial_balance=10000, leverage=Config.LEVERAGE))])
    val_env = DummyVecEnv([lambda: Monitor(TradingEnv(val_df, initial_balance=10000, leverage=Config.LEVERAGE))])

    # 4. Setup PPO Agent
    # MlpPolicy is standard for vector inputs.
    model = PPO("MlpPolicy", train_env, verbose=1, tensorboard_log=Config.RL_LOG_DIR)

    # 5. Callbacks
    eval_callback = EvalCallback(
        val_env,
        best_model_save_path=Config.RL_MODEL_PATH,
        log_path=Config.RL_LOG_DIR,
        eval_freq=1000,
        deterministic=True,
        render=False
    )

    # 6. Train
    total_timesteps = timesteps if timesteps else Config.RL_TIMESTEPS
    logging.info(f"Starting Training for {total_timesteps} timesteps...")
    model.learn(total_timesteps=total_timesteps, callback=eval_callback)

    logging.info("Training Complete.")
    model.save("final_model")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--timesteps', type=int, default=100000, help='Number of timesteps')
    args = parser.parse_args()

    train(timesteps=args.timesteps)
