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

        # 2. Fetch Market Data (Funding Rate & Open Interest)
        try:
            print(f"Fetching Market Data (Funding/OI) for {symbol}...")
            # We fetch this in a best-effort manner.
            # Note: Historical funding/OI fetching is extremely rate-limited and slow for long periods.
            # Ideally, this should be done incrementally.
            # For this implementation, we will fetch what we can or mock/fill if API limits hit.

            # Since Bybit V5 historical premium index/funding is pagination-heavy,
            # we will implement a simplified fetcher for recent data or use available public index methods if supported by ccxt.
            # CCXT's fetch_funding_rate_history usually maps to the correct endpoint.

            # Funding Rate
            funding_df = self._fetch_funding_history(symbol, start_time)
            if not funding_df.empty:
                # Merge: Funding rate is usually every 8h. We forward fill it to 1h bars.
                df = df.join(funding_df, how='left')
                df['fundingRate'] = df['fundingRate'].ffill().fillna(0)
            else:
                df['fundingRate'] = 0.0

            # Open Interest (Usually high granularity 5min/15min/1h available)
            # CCXT: fetch_open_interest_history
            oi_df = self._fetch_oi_history(symbol, timeframe, start_time)
            if not oi_df.empty:
                df = df.join(oi_df, how='left')
                df['openInterest'] = df['openInterest'].ffill().fillna(0)
            else:
                df['openInterest'] = 0.0

        except Exception as e:
            print(f"Warning: Failed to fetch additional market data: {e}")
            df['fundingRate'] = 0.0
            df['openInterest'] = 0.0

        # Save to CSV
        filename = f"{symbol.replace('/', '_')}_{timeframe}.csv"
        filepath = os.path.join(self.data_dir, filename)
        df.to_csv(filepath)
        print(f"Saved {len(df)} rows to {filepath}")

        return df

    def _fetch_funding_history(self, symbol, start_time):
        """
        Fetches funding rate history.
        """
        all_funding = []
        since = int(start_time.timestamp() * 1000)
        limit = 200 # Bybit limit

        # Limit to recent 1000 items to avoid long wait in demo
        max_items = 1000

        try:
            while len(all_funding) < max_items:
                funding = self.exchange.fetch_funding_rate_history(symbol, since, limit)
                if not funding:
                    break
                all_funding.extend(funding)
                since = funding[-1]['timestamp'] + 1

                if len(funding) < limit:
                    break
                time.sleep(0.1)

            if not all_funding:
                return pd.DataFrame()

            df = pd.DataFrame(all_funding)
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            # Keep only fundingRate
            return df[['fundingRate']]

        except Exception as e:
            print(f"Error fetching funding history: {e}")
            return pd.DataFrame()

    def _fetch_oi_history(self, symbol, timeframe, start_time):
        """
        Fetches Open Interest history.
        """
        all_oi = []
        since = int(start_time.timestamp() * 1000)
        limit = 200
        max_items = 1000

        try:
            while len(all_oi) < max_items:
                # CCXT fetch_open_interest_history signature varies.
                # Bybit supports: symbol, timeframe, since, limit
                oi = self.exchange.fetch_open_interest_history(symbol, timeframe, since, limit)
                if not oi:
                    break
                all_oi.extend(oi)
                since = oi[-1]['timestamp'] + 1

                if len(oi) < limit:
                    break
                time.sleep(0.1)

            if not all_oi:
                return pd.DataFrame()

            df = pd.DataFrame(all_oi)
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            # 'openInterestValue' is usually the dollar value, 'openInterestAmount' is contracts
            col = 'openInterestValue' if 'openInterestValue' in df.columns else 'openInterestAmount'
            if col in df.columns:
                return df[[col]].rename(columns={col: 'openInterest'})
            return pd.DataFrame()

        except Exception as e:
            # print(f"Error fetching OI history: {e}") # Reduce noise
            return pd.DataFrame()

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
