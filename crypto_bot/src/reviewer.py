try:
    from .journal import Journal
    from .brain import Brain
except ImportError:
    from journal import Journal
    from brain import Brain

class Reviewer:
    def __init__(self, brain, journal):
        self.brain = brain
        self.journal = journal

    def review_trades(self):
        """
        Scans for closed trades without reflection and asks Brain to review them.
        """
        trades = self.journal.get_closed_trades_without_reflection()
        print(f"Found {len(trades)} trades to review.")

        for trade in trades:
            try:
                # Prepare trade data for Brain
                entry = trade['entry_price']
                exit_price = trade['exit_price']
                profit = trade['profit']

                # Calculate percentage
                if entry and entry > 0:
                    profit_percent = ((exit_price - entry) / entry) * 100
                    if trade['side'] == 'sell':
                        profit_percent = -profit_percent # Short profit logic
                else:
                    profit_percent = 0

                trade_result = {
                    'type': trade['side'].upper(),
                    'entry': entry,
                    'exit': exit_price,
                    'profit': profit,
                    'profit_percent': round(profit_percent, 2),
                    'reasoning': trade['reasoning'],
                    'market_context': trade['market_context'] # Already JSON string
                }

                print(f"Reflecting on trade {trade['id']} ({trade['symbol']})...")
                reflection = self.brain.reflect_on_trade(trade_result)

                if reflection:
                    self.journal.update_trade_reflection(trade['id'], reflection)
                    print(f"Saved reflection: {reflection}")

            except Exception as e:
                print(f"Error reviewing trade {trade['id']}: {e}")

if __name__ == "__main__":
    # Test Reviewer
    pass
