import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Exchange Settings
    BYBIT_API_KEY = os.getenv("BYBIT_API_KEY")
    BYBIT_API_SECRET = os.getenv("BYBIT_API_SECRET")
    BYBIT_TESTNET = os.getenv("BYBIT_TESTNET", "True").lower() == "true"

    # LLM Settings
    CEREBRAS_API_KEY = os.getenv("CEREBRAS_API_KEY")
    LLM_MODEL = "llama3.1-70b"  # or similar supported model on Cerebras

    # Trading Settings
    LEVERAGE = 5
    SYMBOLS = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "XRP/USDT", "DOGE/USDT"] # Default list, can be expanded
    TIMEFRAMES = ["15m", "1h", "4h", "1d"]

    # Data Paths
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DATA_DIR = os.path.join(BASE_DIR, "data")
    DB_PATH = os.path.join(DATA_DIR, "trading_journal.db")

    # Risk Management
    RISK_PER_TRADE = 0.02  # 2% risk per trade
    MAX_OPEN_POSITIONS = 3

    # News Feeds
    NEWS_RSS_URLS = [
        "https://cryptopanic.com/news/rss/",
        "https://cointelegraph.com/rss"
    ]

    # Telegram Settings
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

    @staticmethod
    def validate():
        if not Config.CEREBRAS_API_KEY:
            print("Warning: CEREBRAS_API_KEY is missing.")
        if not Config.BYBIT_API_KEY:
            print("Warning: BYBIT_API_KEY is missing.")
        if not Config.TELEGRAM_BOT_TOKEN:
            print("Warning: TELEGRAM_BOT_TOKEN is missing.")
