import pandas as pd
import ta

class Analyzer:
    def __init__(self):
        pass

    def add_indicators(self, df):
        """
        Adds technical indicators to the DataFrame.
        """
        if df.empty:
            return df

        # Ensure data is sorted by date
        df = df.sort_index()

        # RSI (14)
        df['rsi'] = ta.momentum.rsi(df['close'], window=14)

        # MACD
        macd = ta.trend.MACD(df['close'])
        df['macd'] = macd.macd()
        df['macd_signal'] = macd.macd_signal()
        df['macd_diff'] = macd.macd_diff()

        # Bollinger Bands
        bollinger = ta.volatility.BollingerBands(df['close'], window=20, window_dev=2)
        df['bb_high'] = bollinger.bollinger_hband()
        df['bb_low'] = bollinger.bollinger_lband()
        df['bb_mid'] = bollinger.bollinger_mavg()
        df['bb_width'] = (df['bb_high'] - df['bb_low']) / df['bb_mid']

        # ATR (14)
        df['atr'] = ta.volatility.average_true_range(df['high'], df['low'], df['close'], window=14)

        # Moving Averages
        df['sma_20'] = ta.trend.sma_indicator(df['close'], window=20)
        df['sma_50'] = ta.trend.sma_indicator(df['close'], window=50)
        df['ema_200'] = ta.trend.ema_indicator(df['close'], window=200)

        # Volume SMA
        df['vol_sma_20'] = ta.trend.sma_indicator(df['volume'], window=20)

        return df

    def get_market_summary(self, df):
        """
        Returns a summary of the latest market state as a dictionary.
        This is used for the LLM prompt.
        """
        if df.empty:
            return {}

        latest = df.iloc[-1]
        prev = df.iloc[-2]

        summary = {
            'close': latest['close'],
            'volume': latest['volume'],
            'rsi': latest['rsi'],
            'macd': latest['macd'],
            'macd_signal': latest['macd_signal'],
            'bb_width': latest['bb_width'],
            'atr': latest['atr'],
            'trend': 'Bullish' if latest['close'] > latest['sma_50'] else 'Bearish',
            'volatility': 'High' if latest['bb_width'] > df['bb_width'].mean() else 'Low'
        }

        # Calculate price change
        summary['price_change_24h'] = ((latest['close'] - df.iloc[-24]['close']) / df.iloc[-24]['close']) * 100 if len(df) >= 24 else 0

        return summary

    def analyze_trend(self, df):
        """
        Simple rule-based trend analysis (can be used as a fallback or input to LLM).
        """
        latest = df.iloc[-1]
        if latest['close'] > latest['sma_50'] and latest['rsi'] > 50:
            return "Uptrend"
        elif latest['close'] < latest['sma_50'] and latest['rsi'] < 50:
            return "Downtrend"
        else:
            return "Sideways"
