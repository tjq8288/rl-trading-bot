from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import sqlite3
import os
import sys

try:
    from crypto_bot.src.config import Config
except ImportError:
    # If running from dashboard/backend directly
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../crypto_bot/src'))
    try:
        from config import Config
    except ImportError:
        # Fallback to absolute if in root
        sys.path.append(os.path.abspath("crypto_bot/src"))
        from config import Config

app = FastAPI()

class BotStatus(BaseModel):
    running: bool
    last_log: str

@app.get("/")
def read_root():
    return {"status": "Dashboard API is running"}

@app.get("/trades")
def get_trades(limit: int = 50):
    """
    Returns recent trades from DB.
    """
    try:
        conn = sqlite3.connect(Config.DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM trades ORDER BY id DESC LIMIT ?", (limit,))
        rows = cursor.fetchall()
        conn.close()

        return [dict(row) for row in rows]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/stats")
def get_stats():
    """
    Returns win rate and total profit.
    """
    try:
        conn = sqlite3.connect(Config.DB_PATH)
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM trades WHERE exit_time IS NOT NULL")
        total_closed = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM trades WHERE profit > 0")
        wins = cursor.fetchone()[0]

        cursor.execute("SELECT SUM(profit) FROM trades WHERE exit_time IS NOT NULL")
        total_profit = cursor.fetchone()[0] or 0.0

        conn.close()

        win_rate = (wins / total_closed * 100) if total_closed > 0 else 0

        return {
            "total_trades": total_closed,
            "wins": wins,
            "win_rate": round(win_rate, 2),
            "total_profit": round(total_profit, 2)
        }
    except Exception as e:
        return {"error": str(e)}

@app.get("/logs")
def get_logs(lines: int = 20):
    """
    Reads the last N lines from bot.log
    """
    log_path = "bot.log"
    if not os.path.exists(log_path):
        return {"logs": ["Log file not found."]}

    try:
        # Simple tail implementation
        with open(log_path, 'r') as f:
            all_lines = f.readlines()
            return {"logs": all_lines[-lines:]}
    except Exception as e:
        return {"logs": [f"Error reading logs: {e}"]}

@app.get("/rl_status")
def get_rl_status():
    """
    Checks if model exists and returns training info if available.
    """
    model_path = Config.RL_MODEL_PATH + ".zip"
    exists = os.path.exists(model_path)

    # Ideally we would parse tensorboard logs here for reward graph
    # For now just return model status
    return {
        "model_exists": exists,
        "model_path": model_path
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
