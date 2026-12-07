import requests
import sqlite3
import time
from datetime import datetime

DB_PATH = "/home/ubuntu/quantumdex-arbitrage/arbitrage.db"
SYMBOL = "VELODROMEUSDT"
ALLOCATION_USDT = 1000.0  # $500 Spot Beli, $500 Futures Short

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS carry_positions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT,
            entry_time TEXT,
            spot_price REAL,
            futures_price REAL,
            token_qty REAL,
            notional_usd REAL,
            accumulated_funding REAL,
            status TEXT
        );
    """)
    conn.commit()
    conn.close()

def get_market_data():
    s_bbo = requests.get(f"https://api.binance.com/api/v3/ticker/bookTicker?symbol={SYMBOL}", timeout=5).json()
    f_bbo = requests.get(f"https://fapi.binance.com/fapi/v1/ticker/bookTicker?symbol={SYMBOL}", timeout=5).json()
    f_prem = requests.get(f"https://fapi.binance.com/fapi/v1/premiumIndex?symbol={SYMBOL}", timeout=5).json()
    
    spot_ask = float(s_bbo['askPrice'])
    fut_bid = float(f_bbo['bidPrice'])
    funding_rate = float(f_prem['lastFundingRate'])
    next_funding_ms = int(f_prem['nextFundingTime'])
    
    return spot_ask, fut_bid, funding_rate, next_funding_ms

def simulate():
    init_db()
    spot_ask, fut_bid, rate, next_ms = get_market_data()
    
    leg_notional = ALLOCATION_USDT / 2.0
    token_qty = round(leg_notional / spot_ask, 0)
    
    print("=" * 65)
    print(f"SIMULASI ENTRI CASH & CARRY: {SYMBOL}")
    print("=" * 65)
    print(f"Alokasi Total     : ${ALLOCATION_USDT:.2f} USDT ($500 Spot + $500 Margin Fut)")
    print(f"Harga Masuk Spot  : ${spot_ask:.5f} (Beli {token_qty:.0f} token)")
    print(f"Harga Masuk Fut   : ${fut_bid:.5f} (Short {token_qty:.0f} token)")
    print(f"Basis Spread Awal : {((fut_bid - spot_ask) / spot_ask) * 100:+.3f}%")
    print(f"Funding Rate 8-Jam: {rate * 100:+.4f}%")
    
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO carry_positions (symbol, entry_time, spot_price, futures_price, token_qty, notional_usd, accumulated_funding, status)
        VALUES (?, ?, ?, ?, ?, ?, 0.0, 'ACTIVE');
    """, (SYMBOL, datetime.now().strftime('%Y-%m-%d %H:%M:%S'), spot_ask, fut_bid, token_qty, leg_notional))
    conn.commit()
    conn.close()
    
    print("\n[+] Posisi delta-neutral tersimpan di database SQLite (Tabel: carry_positions).")
    print("=" * 65)

if __name__ == "__main__":
    simulate()
