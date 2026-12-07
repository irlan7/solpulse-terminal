import requests
import sqlite3
from datetime import datetime

DB_PATH = "/home/ubuntu/quantumdex-arbitrage/arbitrage.db"

def init_history_table():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS funding_settlement_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            symbol TEXT,
            funding_rate_pct REAL,
            funding_time TEXT
        );
    """)
    conn.commit()
    conn.close()

def log_xvg_funding():
    init_history_table()
    symbol = "XVGUSDT"
    
    # Ambil riwayat penyelesaian funding fee resmi publik dari Binance
    url = f"https://fapi.binance.com/fapi/v1/fundingRate?symbol={symbol}&limit=5"
    res = requests.get(url, timeout=10).json()
    
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    
    print("\n" + "=" * 65)
    print(f"RIWAYAT PENYELESAIAN FUNDING FEE BINANCE ({symbol})")
    print("=" * 65)
    print(f"{'Waktu Settlement (WIB)':<25} | {'Rate (%)':<12} | {'Status'}")
    print("-" * 65)
    
    for item in res:
        f_time_ms = int(item['fundingTime'])
        f_rate = float(item['fundingRate'])
        dt_wib = datetime.fromtimestamp(f_time_ms / 1000.0).strftime('%Y-%m-%d %H:%M:%S')
        rate_pct = f_rate * 100
        
        status = "Positif (Short Untung)" if f_rate > 0 else "Negatif"
        print(f"{dt_wib:<25} | {rate_pct:>+8.4f}%   | {status}")
        
    print("=" * 65 + "\n")
    conn.close()

if __name__ == "__main__":
    log_xvg_funding()
