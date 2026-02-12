import logging
import time

try:
    from .config import Config
except ImportError:
    from config import Config

try:
    import ccxt
except ImportError:
    ccxt = None

class Trader:
    def __init__(self, exchange=None, simulation_mode=False):
        """
        Args:
            exchange (ccxt.exchange): Initialized exchange instance.
            simulation_mode (bool): If True, does not execute real orders.
        """
        self.exchange = exchange
        self.simulation_mode = simulation_mode
        self.positions = {} # For simulation mode: {symbol: {entry, amount, type, sl, tp}}

    def set_leverage(self, symbol, leverage):
        if self.simulation_mode:
            return

        try:
            # Bybit specific
            self.exchange.set_leverage(leverage, symbol)
        except Exception as e:
            print(f"Error setting leverage for {symbol}: {e}")

    def execute_trade(self, symbol, decision):
        """
        Executes a trade based on the decision.

        Args:
            symbol (str): e.g. "BTC/USDT"
            decision (dict): {
                "decision": "BUY" | "SELL" | "HOLD",
                "entry": float | "MARKET",
                "stop_loss": float,
                "take_profit": float,
                "confidence": int
            }
        """
        action = decision.get('decision')
        confidence = decision.get('confidence', 0)

        if action == "HOLD" or confidence < 60:
            print(f"Holding {symbol} (Confidence: {confidence})")
            return None

        # Calculate position size
        entry_price = decision.get('entry')
        stop_loss = decision.get('stop_loss')

        # If entry is MARKET, get current price
        if entry_price == "MARKET":
            ticker = self.get_current_price(symbol)
            entry_price = ticker

        amount = self.calculate_position_size(symbol, entry_price, stop_loss)

        if amount <= 0:
            print(f"Calculated amount is 0. Risk too high or insufficient balance.")
            return None

        side = 'buy' if action == 'BUY' else 'sell'

        print(f"Executing {action} on {symbol}: Entry={entry_price}, SL={stop_loss}, TP={decision.get('take_profit')}, Amount={amount}")

        if self.simulation_mode:
            return self._simulate_order(symbol, side, amount, entry_price, stop_loss, decision.get('take_profit'))
        else:
            return self._execute_real_order(symbol, side, amount, entry_price, stop_loss, decision.get('take_profit'))

    def calculate_position_size(self, symbol, entry_price, stop_loss):
        """
        Calculates position size based on risk per trade.
        Risk = (Entry - SL) * Amount
        Amount = (Account Balance * Risk %) / |Entry - SL|
        """
        if self.simulation_mode:
            balance = 10000 # Mock balance
        else:
            try:
                balance_info = self.exchange.fetch_balance()
                balance = balance_info['USDT']['free']
            except Exception as e:
                print(f"Error fetching balance: {e}")
                return 0

        risk_amount = balance * Config.RISK_PER_TRADE

        if entry_price == 0 or stop_loss == 0 or entry_price == stop_loss:
            return 0

        price_diff = abs(entry_price - stop_loss)
        amount = risk_amount / price_diff

        # Adjust for leverage?
        # Actually risk based sizing usually ignores leverage, but leverage limits max size.
        # Max position value = Balance * Leverage
        max_value = balance * Config.LEVERAGE
        position_value = amount * entry_price

        if position_value > max_value:
            amount = max_value / entry_price

        return amount

    def get_current_price(self, symbol):
        if self.simulation_mode:
            return 50000 # Mock price
        try:
            ticker = self.exchange.fetch_ticker(symbol)
            return ticker['last']
        except Exception:
            return 0

    def _simulate_order(self, symbol, side, amount, entry, sl, tp):
        order = {
            'symbol': symbol,
            'side': side,
            'amount': amount,
            'price': entry,
            'stopLoss': sl,
            'takeProfit': tp,
            'status': 'open',
            'timestamp': time.time() * 1000,
            'id': f"sim_{int(time.time())}"
        }
        self.positions[symbol] = order
        return order

    def _execute_real_order(self, symbol, side, amount, entry, sl, tp):
        try:
            # Set leverage first
            self.set_leverage(symbol, Config.LEVERAGE)

            # Place main order
            # Note: Complex order handling (OTO, OCO) varies by exchange.
            # Usually we place a market/limit order and then SL/TP orders.
            # Bybit V5 supports attaching sl/tp to order.

            params = {
                'stopLoss': sl,
                'takeProfit': tp,
            }

            if entry == "MARKET":
                order = self.exchange.create_market_order(symbol, side, amount, params=params)
            else:
                order = self.exchange.create_limit_order(symbol, side, amount, entry, params=params)

            return order
        except Exception as e:
            print(f"Error executing real order: {e}")
            return None

    def close_position(self, symbol):
        if self.simulation_mode:
            if symbol in self.positions:
                print(f"Simulated position closed for {symbol}")
                del self.positions[symbol]
                return True
            return False

        try:
            # Fetch positions
            positions = self.exchange.fetch_positions([symbol])
            for pos in positions:
                if float(pos['contracts']) > 0:
                    side = 'sell' if pos['side'] == 'long' else 'buy'
                    self.exchange.create_market_order(symbol, side, pos['contracts'])
                    print(f"Closed position for {symbol}")
            return True
        except Exception as e:
            print(f"Error closing position: {e}")
            return False
