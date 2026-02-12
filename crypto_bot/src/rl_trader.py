import pandas as pd
import numpy as np
import logging
import os
from stable_baselines3 import PPO

try:
    from .config import Config
    from .feature_engineering import FeatureEngineer
except ImportError:
    from config import Config
    from feature_engineering import FeatureEngineer

class RLTrader:
    def __init__(self, model_path=None):
        self.model_path = model_path or Config.RL_MODEL_PATH
        self.model = None
        self.fe = FeatureEngineer()

        self.load_model()

    def load_model(self):
        try:
            # Check if zip exists
            path = self.model_path
            if not path.endswith('.zip'):
                path += ".zip"

            if os.path.exists(path):
                self.model = PPO.load(path)
                logging.info(f"RL Model loaded from {path}")
            else:
                logging.warning(f"RL Model not found at {path}.")
        except Exception as e:
            logging.error(f"Failed to load RL model: {e}")

    def get_action(self, df, position=None):
        """
        Predicts action for the latest state in df.
        """
        if not self.model:
            return 0 # HOLD (Default)

        # Engineer Features
        # Note: We need enough history to calculate indicators (e.g. 200 EMA)
        # So df must be at least 200 rows long.
        df_feat = self.fe.add_technical_indicators(df.copy())

        if df_feat.empty:
            return 0

        # Construct Observation
        # Must match TrainingEnv._next_observation logic
        # Feature columns must be identical to training time.
        # Ideally, FeatureEngineer ensures this consistence.

        # We assume FeatureEngineer output columns are stable.
        feature_cols = [c for c in df_feat.columns if c not in ['timestamp', 'open', 'high', 'low', 'close', 'volume']]

        latest_features = df_feat.iloc[-1][feature_cols].values.astype(np.float32)

        # Position State
        side = 0.0
        pnl_pct = 0.0

        if position and position.get('side'):
            # Position dict: {side: 'long'/'short', entry_price: float}
            side = 1.0 if position['side'] == 'long' else -1.0
            current_price = df_feat.iloc[-1]['close']
            entry_price = position['entry_price']

            if position['side'] == 'long':
                pnl_pct = (current_price - entry_price) / entry_price
            else:
                pnl_pct = (entry_price - current_price) / entry_price

            pnl_pct *= Config.LEVERAGE

        # Ensure correct shape
        obs = np.concatenate((latest_features, [side, pnl_pct]))
        obs = np.nan_to_num(obs, nan=0.0, posinf=0.0, neginf=0.0)

        # Predict
        action, _states = self.model.predict(obs, deterministic=True)
        return int(action)
