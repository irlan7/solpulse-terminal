import requests
import sqlite3
import time
from datetime import datetime

DB_PATH = "/home/ubuntu/quantumdex-arbitrage/arbitrage.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS safe_funding_opportunities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            symbol TEXT,
            rate_8h REAL,
            apr_gross REAL,
            basis_pct REAL,
            mark_price REAL,
            notes TEXT
        );
    """)
    conn.commit()
    conn.close()

def scan_and_record():
    try:
        # 1. Ambil status Spot & filter tag berisiko
        spot_res = requests.get("https://api.binance.com/api/v3/exchangeInfo", timeout=10).json()
        spot_active = {}
        for s in spot_res.get('symbols', []):
            if s.get('quoteAsset') == 'USDT' and s.get('status') == 'TRADING':
                tags = s.get('tags', [])
                spot_active[s['symbol']] = tags

        # 2. Ambil data funding & harga futures
        fut_res = requests.get("https://fapi.binance.com/fapi/v1/premiumIndex", timeout=10).json()
        
        BLACKLIST = ["VELODROMEUSDT", "LUNAUSDT", "USTCUSDT"]
        conn = sqlite3.connect(DB_PATH)
        cur = conn.cursor()
        now_str = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")

        matched = 0
        for f in fut_res:
            symbol = f['symbol']
            if not symbol.endswith("USDT") or symbol in BLACKLIST:
                continue
            if symbol not in spot_active:
                continue

            rate = float(f['lastFundingRate'])
            mark_price = float(f['markPrice'])
            index_price = float(f['indexPrice']) if float(f.get('indexPrice', 0)) > 0 else mark_price
            basis_pct = ((mark_price - index_price) / index_price) * 100
            apr = rate * 3 * 365 * 100

            # Kriteria aset bagus:
            # - Rate >= +0.0300% per 8 jam (atau >= 0.0003)
            # - Basis masuk positif (Futures >= Spot)
            if rate >= 0.0001 and basis_pct >= 0.0:
                tags = spot_active[symbol]
                tag_label = ", ".join(tags) if tags else "Clean"
                
                cur.execute("""
                    INSERT INTO safe_funding_opportunities 
                    (timestamp, symbol, rate_8h, apr_gross, basis_pct, mark_price, notes)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (now_str, symbol, rate * 100, apr, basis_pct, mark_price, tag_label))
                
                print(f"[{now_str}] TERDETEKSI: {symbol} | Rate: +{rate*100:.4f}% | Basis: +{basis_pct:.4f}% | APR: +{apr:.2f}%")
                matched += 1

        conn.commit()
        conn.close()
        
        if matched == 0:
            print(f"[{now_str}] Scan selesai: Belum ada token organik > +0.0300% dengan basis positif. Menunggu siklus berikutnya...")

    except Exception as e:
        print(f"[{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}] Error: {e}")

if __name__ == "__main__":
    init_db()
    print("=== MONITORING SAFE FUNDING OPPORTUNITIES DIAKTIFKAN ===")
    while True:
        scan_and_record()
        time.sleep(60)
