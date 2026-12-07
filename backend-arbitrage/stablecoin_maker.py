import requests
import sqlite3
import time
from datetime import datetime

DB_PATH = "/home/ubuntu/quantumdex-arbitrage/arbitrage.db"
SYMBOL = "FDUSDUSDT"

# Parameter Grid Maker
BUY_TARGET = 0.9980     # Beli di area diskon dalam
SELL_TARGET = 0.9982    # Jual di area pemulihan / resistensi
ORDER_QTY = 1000.0      # Ukuran per order (integer sesuai stepSize=1.0)
INITIAL_USDT = 5000.0
INITIAL_FDUSD = 0.0

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS stable_state (
            id INTEGER PRIMARY KEY,
            usdt_bal REAL,
            fdusd_bal REAL,
            active_side TEXT,
            active_price REAL,
            updated_at TEXT
        );
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS stable_trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT,
            side TEXT,
            price REAL,
            qty REAL,
            notional REAL,
            profit_usdt REAL
        );
    """)
    cur.execute("SELECT COUNT(*) FROM stable_state WHERE id = 1;")
    if cur.fetchone()[0] == 0:
        cur.execute("""
            INSERT INTO stable_state (id, usdt_bal, fdusd_bal, active_side, active_price, updated_at)
            VALUES (1, ?, ?, 'BUY', ?, ?);
        """, (INITIAL_USDT, INITIAL_FDUSD, BUY_TARGET, datetime.utcnow().isoformat()))
    conn.commit()
    conn.close()

def get_bbo():
    url = f"https://api.binance.com/api/v3/ticker/bookTicker?symbol={SYMBOL}"
    res = requests.get(url, timeout=5).json()
    return float(res['bidPrice']), float(res['bidQty']), float(res['askPrice']), float(res['askQty'])

def run_maker_engine():
    init_db()
    print("=== ENGINE STABLECOIN RANGE-MAKER (FDUSD/USDT) AKTIF ===")
    print(f"Target Beli: <= ${BUY_TARGET:.4f} | Target Jual: >= ${SELL_TARGET:.4f}")
    print(f"Lot Size   : {ORDER_QTY:.0f} FDUSD | Notional: ~${ORDER_QTY * BUY_TARGET:.2f} USDT")
    
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT usdt_bal, fdusd_bal, active_side, active_price FROM stable_state WHERE id = 1;")
    usdt_bal, fdusd_bal, active_side, active_price = cur.fetchone()
    conn.close()

    print(f"Saldo Awal : USDT: ${usdt_bal:.2f} | FDUSD: {fdusd_bal:.0f}")

    last_log_time = 0

    while True:
        try:
            bid_p, bid_q, ask_p, ask_q = get_bbo()
            now = time.time()
            now_str = datetime.now().strftime('%H:%M:%S')

            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()

            if active_side == 'BUY':
                if ask_p <= BUY_TARGET:
                    cost = ORDER_QTY * BUY_TARGET
                    if usdt_bal >= cost:
                        usdt_bal -= cost
                        fdusd_bal += ORDER_QTY
                        active_side = 'SELL'
                        active_price = SELL_TARGET
                        
                        cur.execute("""
                            INSERT INTO stable_trades (timestamp, side, price, qty, notional, profit_usdt)
                            VALUES (?, 'BUY', ?, ?, ?, 0.0);
                        """, (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), BUY_TARGET, ORDER_QTY, cost))
                        
                        cur.execute("""
                            UPDATE stable_state 
                            SET usdt_bal = ?, fdusd_bal = ?, active_side = ?, active_price = ?, updated_at = ?
                            WHERE id = 1;
                        """, (usdt_bal, fdusd_bal, active_side, active_price, datetime.utcnow().isoformat()))
                        conn.commit()
                        print(f"[{now_str}] 🟢 [FILLED BUY] {ORDER_QTY:.0f} FDUSD @ ${BUY_TARGET:.4f} | Saldo USDT: ${usdt_bal:.2f}", flush=True)

            elif active_side == 'SELL':
                if bid_p >= SELL_TARGET:
                    revenue = ORDER_QTY * SELL_TARGET
                    buy_cost = ORDER_QTY * BUY_TARGET
                    cycle_profit = revenue - buy_cost
                    
                    if fdusd_bal >= ORDER_QTY:
                        fdusd_bal -= ORDER_QTY
                        usdt_bal += revenue
                        active_side = 'BUY'
                        active_price = BUY_TARGET
                        
                        cur.execute("""
                            INSERT INTO stable_trades (timestamp, side, price, qty, notional, profit_usdt)
                            VALUES (?, 'SELL', ?, ?, ?, ?);
                        """, (datetime.now().strftime('%Y-%m-%d %H:%M:%S'), SELL_TARGET, ORDER_QTY, revenue, cycle_profit))
                        
                        cur.execute("""
                            UPDATE stable_state 
                            SET usdt_bal = ?, fdusd_bal = ?, active_side = ?, active_price = ?, updated_at = ?
                            WHERE id = 1;
                        """, (usdt_bal, fdusd_bal, active_side, active_price, datetime.utcnow().isoformat()))
                        conn.commit()
                        print(f"[{now_str}] 🔴 [FILLED SELL] {ORDER_QTY:.0f} FDUSD @ ${SELL_TARGET:.4f} | Profit Siklus: +${cycle_profit:.2f} | Total USDT: ${usdt_bal:.2f}", flush=True)

            conn.close()

            # Cetak log heartbeat setiap 30 detik ke journalctl
            if now - last_log_time >= 30:
                status_target = f"Waiting Bid >= ${SELL_TARGET:.4f}" if active_side == 'SELL' else f"Waiting Ask <= ${BUY_TARGET:.4f}"
                print(f"[{now_str}] Market BBO: {bid_p:.4f}/{ask_p:.4f} | Antrean: [{active_side} @ ${active_price:.4f}] ({status_target})", flush=True)
                last_log_time = now

            time.sleep(3)

        except Exception as e:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] [Loop Error]: {e}", flush=True)
            time.sleep(5)

if __name__ == "__main__":
    run_maker_engine()
