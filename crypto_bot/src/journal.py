import sqlite3
import json
import logging

try:
    from .config import Config
except ImportError:
    from config import Config

class Journal:
    def __init__(self):
        self.db_path = Config.DB_PATH
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                symbol TEXT,
                side TEXT,
                entry_price REAL,
                exit_price REAL,
                stop_loss REAL,
                take_profit REAL,
                entry_time TEXT,
                exit_time TEXT,
                profit REAL,
                market_context TEXT,
                reasoning TEXT,
                reflection TEXT
            )
        ''')

        conn.commit()
        conn.close()

    def log_trade(self, trade_data):
        """
        Logs a new trade entry.
        trade_data: dict
        Returns: trade_id
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO trades (symbol, side, entry_price, stop_loss, take_profit, entry_time, market_context, reasoning)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            trade_data['symbol'],
            trade_data['side'],
            trade_data['entry_price'],
            trade_data['stop_loss'],
            trade_data['take_profit'],
            trade_data['entry_time'],
            json.dumps(trade_data.get('market_context', {})),
            trade_data.get('reasoning', '')
        ))

        trade_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return trade_id

    def update_trade_exit(self, trade_id, exit_data):
        """
        Updates a trade with exit details.
        exit_data: {exit_price, exit_time, profit}
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE trades
            SET exit_price = ?, exit_time = ?, profit = ?
            WHERE id = ?
        ''', (
            exit_data['exit_price'],
            exit_data['exit_time'],
            exit_data['profit'],
            trade_id
        ))

        conn.commit()
        conn.close()

    def update_trade_reflection(self, trade_id, reflection):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE trades
            SET reflection = ?
            WHERE id = ?
        ''', (reflection, trade_id))

        conn.commit()
        conn.close()

    def get_closed_trades_without_reflection(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT * FROM trades
            WHERE exit_time IS NOT NULL AND reflection IS NULL
        ''')

        rows = cursor.fetchall()
        trades = [dict(row) for row in rows]
        conn.close()
        return trades

    def get_recent_lessons(self, limit=5):
        """
        Returns a string summary of recent lessons (reflections).
        """
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT reflection FROM trades
            WHERE reflection IS NOT NULL
            ORDER BY id DESC
            LIMIT ?
        ''', (limit,))

        rows = cursor.fetchall()
        conn.close()

        lessons = [row[0] for row in rows if row[0]]
        return "\n".join([f"- {l}" for l in lessons])

    def get_trade_history_summary(self, limit=10):
        """
        Returns a summary of past trades for context.
        """
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('''
            SELECT symbol, side, profit, reflection FROM trades
            WHERE exit_time IS NOT NULL
            ORDER BY id DESC
            LIMIT ?
        ''', (limit,))

        rows = cursor.fetchall()
        conn.close()

        summary = []
        for row in rows:
            result = "WIN" if row['profit'] > 0 else "LOSS"
            summary.append(f"{row['symbol']} ({row['side']}): {result} (Profit: {row['profit']:.2f}). Lesson: {row['reflection'] or 'None'}")

        return "\n".join(summary)
