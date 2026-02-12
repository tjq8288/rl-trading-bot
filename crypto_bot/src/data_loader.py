import ccxt
import pandas as pd
import time
import os
import feedparser
from datetime import datetime, timedelta

try:
    from .config import Config
except ImportError:
    from config import Config

class DataLoader:
    def __init__(self):
        exchange_config = {
            'enableRateLimit': True,
            'timeout': 10000, # 10s timeout
            'options': {
                'defaultType': 'linear',  # 'linear' for USDT perpetuals on Bybit V5
            }
        }
        if Config.BYBIT_API_KEY and Config.BYBIT_API_SECRET:
            exchange_config['apiKey'] = Config.BYBIT_API_KEY
            exchange_config['secret'] = Config.BYBIT_API_SECRET

        self.exchange = ccxt.bybit(exchange_config)

        if Config.BYBIT_TESTNET:
            self.exchange.set_sandbox_mode(True)

        self.data_dir = Config.DATA_DIR
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)

    def fetch_historical_data(self, symbol, timeframe, days=365):
        """
        Fetches historical OHLCV data + Funding Rates.
        """
        print(f"Fetching {timeframe} data for {symbol} (last {days} days)...")

        start_time = datetime.now() - timedelta(days=days)
        since = self.exchange.parse8601(start_time.isoformat())
        all_ohlcv = []

        # 1. Fetch OHLCV
        while True:
            try:
                # print(f"Fetching OHLCV from {pd.to_datetime(since, unit='ms')}...")
                ohlcv = self.exchange.fetch_ohlcv(symbol, timeframe, since, limit=1000)
                if not ohlcv:
                    break

                all_ohlcv.extend(ohlcv)
                since = ohlcv[-1][0] + 1 # Move to next timestamp

                if len(ohlcv) < 1000:
                    break

                time.sleep(self.exchange.rateLimit / 1000)

            except Exception as e:
                print(f"Error fetching OHLCV for {symbol}: {e}")
                time.sleep(5)

        df = pd.DataFrame(all_ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('timestamp', inplace=True)

        # 2. Fetch Funding Rate (Bybit Specific - Premium Index or Funding History)
        # Fetching historical funding rate can be heavy. For simplicity, we might just use OHLCV for now
        # or fetch recent funding rates if API supports it easily.
        # Bybit V5: get_funding_rate_history
        # Implementing robust historical funding rate fetching is complex due to rate limits and pagination.
        # We will skip historical funding rate for now to ensure stability,
        # but in a real massive data collection phase, we would implement it.

        # Save to CSV
        filename = f"{symbol.replace('/', '_')}_{timeframe}.csv"
        filepath = os.path.join(self.data_dir, filename)
        df.to_csv(filepath)
        print(f"Saved {len(df)} rows to {filepath}")

        return df

    def load_all_data(self, days=365):
        """
        Fetches data for all configured symbols and timeframes.
        """
        for symbol in Config.SYMBOLS:
            for tf in Config.TIMEFRAMES:
                try:
                    self.load_data(symbol, tf) # Checks cache first, or fetches
                except Exception as e:
                    print(f"Failed to load data for {symbol} {tf}: {e}")

    def load_data(self, symbol, timeframe):
        """
        Loads data from CSV if exists, otherwise fetches it.
        """
        filename = f"{symbol.replace('/', '_')}_{timeframe}.csv"
        filepath = os.path.join(self.data_dir, filename)

        if os.path.exists(filepath):
            # Check if data is up to date? For now, just load it.
            # Ideally we should fetch only new data and append.
            # But for simplicity, let's just load.
            df = pd.read_csv(filepath, index_col='timestamp', parse_dates=True)
            return df
        else:
            return self.fetch_historical_data(symbol, timeframe)

    def fetch_news(self):
        """
        Fetches news from RSS feeds defined in Config.
        Returns a list of dictionaries with title, link, summary, published date.
        """
        news_items = []
        for url in Config.NEWS_RSS_URLS:
            try:
                feed = feedparser.parse(url)
                for entry in feed.entries:
                    news_items.append({
                        'title': entry.title,
                        'link': entry.link,
                        'summary': getattr(entry, 'summary', ''),
                        'published': getattr(entry, 'published', datetime.now().isoformat()),
                        'source': url
                    })
            except Exception as e:
                print(f"Error fetching news from {url}: {e}")

        # Sort by published date (descending)
        # Note: parsing dates from RSS can be tricky as formats vary.
        # For this prototype, we'll keep it simple or use raw string if parsing fails.
        return news_items[:20] # Return top 20 news items

    def get_active_symbols(self, limit=None):
        """
        Fetches active USDT perpetual symbols from Bybit.
        Returns a list of symbols (e.g., ['BTC/USDT', ...])
        """
        try:
            markets = self.exchange.load_markets()
            symbols = [
                symbol for symbol, market in markets.items()
                if market['active'] and market['linear'] and market['quote'] == 'USDT'
            ]
            if limit:
                return symbols[:limit]
            return symbols
        except Exception as e:
            print(f"Error fetching symbols: {e}")
            return []

if __name__ == "__main__":
    # Test the loader
    loader = DataLoader()
    # Test fetching BTC data
    # data = loader.fetch_historical_data("BTC/USDT", "1d", days=30)
    # print(data.head())

    # Test fetching news
    news = loader.fetch_news()
    for n in news[:5]:
        print(f"- {n['title']} ({n['published']})")
