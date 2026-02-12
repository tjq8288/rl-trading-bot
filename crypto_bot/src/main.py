import time
import argparse
import logging
from datetime import datetime

try:
    from .config import Config
    from .data_loader import DataLoader
    from .rl_trader import RLTrader
    from .trader import Trader
    from .journal import Journal
    from .telegram_bot import TelegramBot
except ImportError:
    # Fallback for running as script
    try:
        from config import Config
        from data_loader import DataLoader
        from rl_trader import RLTrader
        from trader import Trader
        from journal import Journal
        from telegram_bot import TelegramBot
    except ImportError:
        # Fallback for running from root
        from crypto_bot.src.config import Config
        from crypto_bot.src.data_loader import DataLoader
        from crypto_bot.src.rl_trader import RLTrader
        from crypto_bot.src.trader import Trader
        from crypto_bot.src.journal import Journal
        from crypto_bot.src.telegram_bot import TelegramBot

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("bot.log"),
        logging.StreamHandler()
    ]
)

class CryptoBot:
    def __init__(self, mode='paper'):
        self.mode = mode
        logging.info(f"Initializing CryptoBot in {mode} mode...")

        self.loader = DataLoader()
        self.rl_agent = RLTrader()
        self.journal = Journal()
        self.telegram = TelegramBot()

        simulation = (mode == 'simulate')
        self.trader = Trader(simulation_mode=simulation)

        self.news_cache = []
        self.last_news_fetch = 0

    def run(self):
        logging.info("Bot started.")
        self.telegram.notify_status(f"🚀 Bot Started (Mode: {self.mode})")
        while True:
            try:
                self.run_cycle()
                logging.info("Cycle completed. Sleeping for 15 minutes...")
                time.sleep(900) # 15 minutes
            except KeyboardInterrupt:
                logging.info("Bot stopped by user.")
                self.telegram.notify_status("🛑 Bot Stopped by User")
                break
            except Exception as e:
                logging.error(f"Error in main loop: {e}")
                self.telegram.notify_error("Main Loop", e)
                time.sleep(60)

    def run_cycle(self):
        # 1. Update News (Still good for dashboard)
        if time.time() - self.last_news_fetch > 14400:
            logging.info("Fetching news...")
            self.news_cache = self.loader.fetch_news()
            self.last_news_fetch = time.time()

        # 2. Process Symbols
        active_symbols = Config.SYMBOLS
        for symbol in active_symbols:
            self.process_symbol(symbol)

    def process_symbol(self, symbol):
        logging.info(f"Processing {symbol}...")

        # Fetch Data (Need enough for features)
        df = self.loader.fetch_historical_data(symbol, "1h", days=30)
        if len(df) < 200:
            logging.warning(f"Not enough data for {symbol}")
            return

        # Get Current Position Status
        # For simplicity in simulation, we check local state in Trader
        # For real trading, Trader should query exchange.
        # Here we assume Trader knows current position for symbol.
        position = self.trader.positions.get(symbol)

        # RL Agent Action
        action = self.rl_agent.get_action(df, position)

        # Map Action to Decision
        # 0=HOLD/CLOSE, 1=LONG, 2=SHORT

        decision = {}
        current_price = df.iloc[-1]['close']

        if action == 1: # LONG
            decision = {
                "decision": "BUY",
                "entry": "MARKET",
                "stop_loss": current_price * 0.95, # 5% SL Placeholder (RL should ideally output SL too or use fixed)
                "take_profit": current_price * 1.10,
                "confidence": 100,
                "reasoning": "RL Agent Signal: LONG"
            }
        elif action == 2: # SHORT
            decision = {
                "decision": "SELL",
                "entry": "MARKET",
                "stop_loss": current_price * 1.05,
                "take_profit": current_price * 0.90,
                "confidence": 100,
                "reasoning": "RL Agent Signal: SHORT"
            }
        else: # HOLD/CLOSE
             # If we have a position and action is 0, we might want to close it?
             # In TrainingEnv, 0 meant close/hold.
             # Let's interpret 0 as "Exit/Cash".
             if position:
                 # Close Position
                 # How to signal close to Trader?
                 # Trader.execute_trade expects BUY/SELL.
                 # We need to implement close logic.
                 self.trader.close_position(symbol)
                 logging.info(f"RL Agent Signal: CLOSE {symbol}")
                 return

             decision = {"decision": "HOLD", "confidence": 0}

        logging.info(f"RL Action for {symbol}: {action} -> {decision.get('decision')}")

        # Execute
        order = self.trader.execute_trade(symbol, decision)

        if order:
            logging.info(f"Trade executed: {order}")
            self.telegram.notify_trade(
                symbol,
                decision['decision'],
                order.get('price') or current_price,
                decision.get('stop_loss'),
                decision.get('take_profit'),
                decision.get('reasoning')
            )

            trade_data = {
                'symbol': symbol,
                'side': decision['decision'].lower(),
                'entry_price': order.get('price') or current_price,
                'stop_loss': decision.get('stop_loss'),
                'take_profit': decision.get('take_profit'),
                'entry_time': datetime.now().isoformat(),
                'market_context': {}, # Summary removed
                'reasoning': decision.get('reasoning')
            }
            self.journal.log_trade(trade_data)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Crypto Trading Bot')
    parser.add_argument('--mode', choices=['paper', 'live', 'simulate'], default='paper', help='Trading mode')
    args = parser.parse_args()

    bot = CryptoBot(mode=args.mode)
    bot.run()
