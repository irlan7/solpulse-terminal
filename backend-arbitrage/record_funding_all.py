import requests
import sqlite3
from datetime import datetime

DB_PATH = "/home/ubuntu/quantumdex-arbitrage/arbitrage.db"
SYMBOLS = ["XVGUSDT", "HOTUSDT"]

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS combined_funding_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp_wib TEXT,
            symbol TEXT,
            funding_rate_pct REAL,
            UNIQUE(timestamp_wib, symbol)
        );
    """)
    conn.commit()
    conn.close()

def record_funding():
    init_db()
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    
    for symbol in SYMBOLS:
        url = f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={symbol}&limit=1"
        try:
            res = requests.get(url, timeout=10).json()
            if res:
                item = res[0]
                f_time_ms = int(item['fundingTime'])
                f_rate = float(item['fundingRate']) * 100
                time_wib = datetime.fromtimestamp(f_time_ms / 1000.0).strftime('%Y-%m-%d %H:%M:%S')
                
                cur.execute("""
                    INSERT OR IGNORE INTO combined_funding_history (timestamp_wib, symbol, funding_rate_pct)
                    VALUES (?, ?, ?)
                """, (time_wib, symbol, f_rate))
                print(f"[{symbol}] {time_wib} | Rate: {f_rate:+.4f}% tersimpan.")
        except Exception as e:
            print(f"Error fetching {symbol}: {e}")
            
    conn.commit()
    conn.close()

if __name__ == "__main__":
    record_funding()
