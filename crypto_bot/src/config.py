import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Exchange Settings
    BYBIT_API_KEY = os.getenv("BYBIT_API_KEY")
    BYBIT_API_SECRET = os.getenv("BYBIT_API_SECRET")
    BYBIT_TESTNET = os.getenv("BYBIT_TESTNET", "True").lower() == "true"

    # RL Settings
    RL_TIMESTEPS = 100000  # Total timesteps for training
    RL_MODEL_PATH = "best_model"
    RL_LOG_DIR = "logs"

    # Trading Settings
    LEVERAGE = 5
    SYMBOLS = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "XRP/USDT", "DOGE/USDT", "ADA/USDT", "BNB/USDT", "MATIC/USDT", "DOT/USDT", "AVAX/USDT"] # Expanded list
    TIMEFRAMES = ["15m", "1h", "4h", "1d"]

    # Data Paths
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DATA_DIR = os.path.join(BASE_DIR, "data")
    DB_PATH = os.path.join(DATA_DIR, "trading_journal.db")

    # Risk Management
    RISK_PER_TRADE = 0.02  # 2% risk per trade
    MAX_OPEN_POSITIONS = 3

    # News Feeds (Still useful for context/dashboard, though not primary for RL yet without complex NLP)
    NEWS_RSS_URLS = [
        "https://cryptopanic.com/news/rss/",
        "https://cointelegraph.com/rss"
    ]

    # Telegram Settings
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

    @staticmethod
    def validate():
        if not Config.BYBIT_API_KEY:
            print("Warning: BYBIT_API_KEY is missing.")
        if not Config.TELEGRAM_BOT_TOKEN:
            print("Warning: TELEGRAM_BOT_TOKEN is missing.")
