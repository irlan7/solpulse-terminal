import requests
import sqlite3
from datetime import datetime

DB_PATH = "/home/ubuntu/quantumdex-arbitrage/arbitrage.db"
SYMBOL = "HOTUSDT"

def init_hot_table():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS hot_funding_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp_utc TEXT,
            timestamp_wib TEXT,
            symbol TEXT,
            funding_rate_pct REAL,
            direction TEXT
        );
    """)
    conn.commit()
    conn.close()

def log_hot_funding():
    init_hot_table()
    url = f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={SYMBOL}&limit=5"
    
    try:
        res = requests.get(url, timeout=10).json()
    except Exception as e:
        print(f"Error mengambil data: {e}")
        return

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    
    print("\n" + "=" * 70)
    print(f"AUDIT RIWAYAT FUNDING FEE BINANCE ({SYMBOL})")
    print("=" * 70)
    print(f"{'Settlement (WIB)':<22} | {'Rate (%)':<10} | {'Status'}")
    print("-" * 70)
    
    for item in res:
        f_time_ms = int(item['fundingTime'])
        f_rate = float(item['fundingRate'])
        rate_pct = f_rate * 100
        
        # Konversi UTC ke WIB (+7 jam)
        dt_utc = datetime.utcfromtimestamp(f_time_ms / 1000.0)
        dt_wib = datetime.fromtimestamp(f_time_ms / 1000.0)
        
        time_utc_str = dt_utc.strftime('%Y-%m-%d %H:%M:%S UTC')
        time_wib_str = dt_wib.strftime('%Y-%m-%d %H:%M:%S')
        
        status = "Positif (Short Untung)" if f_rate > 0 else "Negatif"
        print(f"{time_wib_str:<22} | {rate_pct:>+7.4f}%  | {status}")
        
        cur.execute("""
            INSERT OR IGNORE INTO hot_funding_history 
            (timestamp_utc, timestamp_wib, symbol, funding_rate_pct, direction)
            VALUES (?, ?, ?, ?, ?)
        """, (time_utc_str, time_wib_str, SYMBOL, rate_pct, status))
        
    conn.commit()
    conn.close()
    print("=" * 70 + "\n")

if __name__ == "__main__":
    log_hot_funding()
