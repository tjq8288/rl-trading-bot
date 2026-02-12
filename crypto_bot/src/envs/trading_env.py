import gymnasium as gym
from gymnasium import spaces
import numpy as np
import pandas as pd

class TradingEnv(gym.Env):
    metadata = {'render_modes': ['human']}

    def __init__(self, df, initial_balance=10000, commission=0.0006, leverage=5):
        super(TradingEnv, self).__init__()

        self.df = df
        self.initial_balance = initial_balance
        self.commission = commission
        self.leverage = leverage

        # Action Space: 0=HOLD/CLOSE, 1=LONG, 2=SHORT
        self.action_space = spaces.Discrete(3)

        # Observation Space
        # Calculate shape: Features + 2 (Position Side, Unrealized PnL %)
        # Assuming df columns are relevant features except 'timestamp'
        # We also need 'close' for PnL calculation but might not be in observation if normalized features are used.
        # Let's assume input df has normalized features AND close price (for internal calc).

        self.feature_cols = [c for c in df.columns if c not in ['timestamp', 'open', 'high', 'low', 'close', 'volume']]

        obs_shape = (len(self.feature_cols) + 2,)
        self.observation_space = spaces.Box(low=-np.inf, high=np.inf, shape=obs_shape, dtype=np.float32)

        self.reset()

    def reset(self, seed=None, options=None):
        super().reset(seed=seed)

        self.balance = self.initial_balance # Total Equity (Realized)
        self.net_worth = self.initial_balance # Total Equity (Unrealized)
        self.max_net_worth = self.initial_balance
        self.position = None # {'side': 'long'/'short', 'entry_price': float, 'size': float, 'cost': float}

        self.current_step = 0
        self.max_steps = len(self.df) - 1

        return self._next_observation(), {}

    def _next_observation(self):
        # Get features for current step
        # Handle case where features might be missing (e.g. at end)
        if self.current_step < len(self.df):
            features = self.df.iloc[self.current_step][self.feature_cols].values.astype(np.float32)
            current_price = self.df.iloc[self.current_step]['close']
        else:
            features = np.zeros(len(self.feature_cols), dtype=np.float32)
            current_price = 0

        # Position State
        side = 0.0
        pnl_pct = 0.0

        if self.position and current_price > 0:
            side = 1.0 if self.position['side'] == 'long' else -1.0
            entry_price = self.position['entry_price']

            if self.position['side'] == 'long':
                pnl_pct = (current_price - entry_price) / entry_price
            else:
                pnl_pct = (entry_price - current_price) / entry_price

            # Leverage effect
            pnl_pct *= self.leverage

        obs = np.concatenate((features, [side, pnl_pct]))

        # Handle NaNs/Infs
        obs = np.nan_to_num(obs, nan=0.0, posinf=0.0, neginf=0.0)
        return obs.astype(np.float32)

    def step(self, action):
        current_price = self.df.iloc[self.current_step]['close']
        terminated = False
        truncated = False

        prev_net_worth = self.net_worth

        # Execute Action
        if action == 1: # LONG
            if self.position:
                if self.position['side'] == 'short':
                    self._close_position(current_price)
                    self._open_position('long', current_price)
                # If already long, hold
            else:
                self._open_position('long', current_price)

        elif action == 2: # SHORT
            if self.position:
                if self.position['side'] == 'long':
                    self._close_position(current_price)
                    self._open_position('short', current_price)
                # If already short, hold
            else:
                self._open_position('short', current_price)

        elif action == 0: # HOLD/CLOSE
            # Close Position (Cash)
            if self.position:
                self._close_position(current_price)

        # Update Net Worth
        self.net_worth = self._calculate_net_worth(current_price)
        self.max_net_worth = max(self.net_worth, self.max_net_worth)

        # Calculate Reward (Log Return of Net Worth)
        if prev_net_worth > 0 and self.net_worth > 0:
            step_reward = np.log(self.net_worth / prev_net_worth)
        else:
            step_reward = -1 # Significant penalty for busting

        # Scale reward
        step_reward *= 100

        # Advance Time
        self.current_step += 1

        if self.current_step >= self.max_steps:
            truncated = True

        # Bankruptcy Check
        if self.net_worth <= self.initial_balance * 0.1: # 90% Loss
            terminated = True
            step_reward = -100 # Big Penalty

        info = {
            'net_worth': self.net_worth,
            'max_net_worth': self.max_net_worth,
            'step_reward': step_reward
        }

        return self._next_observation(), step_reward, terminated, truncated, info

    def _open_position(self, side, price):
        # Calculate size based on available balance (Equity)
        # We use full available balance as margin
        margin = self.balance

        if margin <= 0:
            return # Cannot open

        # Leverage Size
        notional_value = margin * self.leverage
        size = notional_value / price

        # Commission (on Notional Value)
        fee = notional_value * self.commission

        # Deduct Fee from Balance (Equity)
        self.balance -= fee

        self.position = {
            'side': side,
            'entry_price': price,
            'size': size,
            'margin': margin
        }

    def _close_position(self, price):
        if not self.position:
            return

        size = self.position['size']
        entry = self.position['entry_price']
        side = self.position['side']

        # Calculate PnL
        if side == 'long':
            pnl = (price - entry) * size
        else:
            pnl = (entry - price) * size

        # Commission on Exit (Notional Value = Size * Exit Price)
        exit_value = size * price
        fee = exit_value * self.commission

        # Update Balance (Equity)
        # Balance = Old Balance + PnL - Fee
        self.balance += pnl
        self.balance -= fee

        self.position = None

    def _calculate_net_worth(self, current_price):
        # Net Worth = Balance (Realized Equity) + Unrealized PnL
        equity = self.balance
        if self.position:
            size = self.position['size']
            entry = self.position['entry_price']
            side = self.position['side']

            if side == 'long':
                unrealized_pnl = (current_price - entry) * size
            else:
                unrealized_pnl = (entry - current_price) * size

            equity += unrealized_pnl

        return equity

    def render(self, mode='human'):
        print(f"Step: {self.current_step}, Net Worth: {self.net_worth:.2f}, Position: {self.position['side'] if self.position else 'None'}")
