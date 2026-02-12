import time
import argparse
import logging
from datetime import datetime

try:
    from .config import Config
    from .data_loader import DataLoader
    from .analyzer import Analyzer
    from .brain import Brain
    from .trader import Trader
    from .journal import Journal
    from .reviewer import Reviewer
    from .telegram_bot import TelegramBot
except ImportError:
    # Fallback for running as script
    try:
        from config import Config
        from data_loader import DataLoader
        from analyzer import Analyzer
        from brain import Brain
        from trader import Trader
        from journal import Journal
        from reviewer import Reviewer
        from telegram_bot import TelegramBot
    except ImportError:
        # Fallback for running from root
        from crypto_bot.src.config import Config
        from crypto_bot.src.data_loader import DataLoader
        from crypto_bot.src.analyzer import Analyzer
        from crypto_bot.src.brain import Brain
        from crypto_bot.src.trader import Trader
        from crypto_bot.src.journal import Journal
        from crypto_bot.src.reviewer import Reviewer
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
        self.analyzer = Analyzer()
        self.brain = Brain()
        self.journal = Journal()
        self.telegram = TelegramBot()

        simulation = (mode == 'simulate')
        self.trader = Trader(simulation_mode=simulation)

        self.reviewer = Reviewer(self.brain, self.journal)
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
        # 1. Update News (every 4 hours)
        if time.time() - self.last_news_fetch > 14400:
            logging.info("Fetching news...")
            self.news_cache = self.loader.fetch_news()
            self.last_news_fetch = time.time()

        # 2. Review Past Trades
        logging.info("Reviewing past trades...")
        self.reviewer.review_trades()

        # 3. Get Lessons
        lessons = self.journal.get_recent_lessons()

        # 4. Analyze and Trade per Symbol
        active_symbols = Config.SYMBOLS
        for symbol in active_symbols:
            self.process_symbol(symbol, lessons)

    def process_symbol(self, symbol, lessons):
        logging.info(f"Processing {symbol}...")

        # Fetch Data
        df = self.loader.fetch_historical_data(symbol, "1h", days=30)
        if df.empty:
            logging.warning(f"No data for {symbol}")
            return

        # Analyze
        df = self.analyzer.add_indicators(df)
        market_summary = self.analyzer.get_market_summary(df)

        # Ask Brain
        logging.info(f"Asking Brain about {symbol}...")
        decision = self.brain.analyze_market(market_summary, self.news_cache, lessons)

        logging.info(f"Brain decision for {symbol}: {decision.get('decision')} (Confidence: {decision.get('confidence')})")

        # Execute
        order = self.trader.execute_trade(symbol, decision)

        if order:
            logging.info(f"Trade executed: {order}")
            # Notify Telegram
            self.telegram.notify_trade(
                symbol,
                decision['decision'],
                order.get('price') or decision['entry'],
                decision['stop_loss'],
                decision['take_profit'],
                decision.get('reasoning', 'No reasoning provided')
            )

            # Log to Journal
            trade_data = {
                'symbol': symbol,
                'side': decision['decision'].lower(), # 'buy' or 'sell'
                'entry_price': order.get('price') or decision['entry'],
                'stop_loss': decision['stop_loss'],
                'take_profit': decision['take_profit'],
                'entry_time': datetime.now().isoformat(),
                'market_context': market_summary,
                'reasoning': decision.get('reasoning', '')
            }
            self.journal.log_trade(trade_data)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Crypto Trading Bot')
    parser.add_argument('--mode', choices=['paper', 'live', 'simulate'], default='paper', help='Trading mode')
    args = parser.parse_args()

    bot = CryptoBot(mode=args.mode)
    bot.run()
