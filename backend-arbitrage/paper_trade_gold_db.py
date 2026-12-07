import time
import requests
import sqlite3
import os

DB_PATH = "/home/ubuntu/quantumdex-arbitrage/arbitrage.db"

# ======================== KONFIGURASI ========================
DEFAULT_INITIAL_USDT = 5000.0
DEFAULT_INITIAL_PAXG = 2.0
DEFAULT_INITIAL_XAUT = 0.0

MAX_EXPOSURE_OZ = 2.0
TRADE_LOT_OZ = 0.5

# AUDIT FEE 4-KAKI:
# Tiap kaki = 0.075% (Taker fee diskon BNB). 
# Siklus penuh (Expand 2 kaki + Unwind 2 kaki) = 0.300% total notional.
TAKER_FEE_RATE = 0.00075
FULL_CYCLE_FEE_PCT = (TAKER_FEE_RATE * 4) * 100  # 0.300%
MIN_TARGET_NET_CYCLE_PCT = 0.05                 # Wajib sisa net profit minimal +0.05% per siklus 4-kaki

# Kriteria Pemicu:
# Untuk bisa profit net >= 0.05% saat unwind di spread 0.0%, 
# maka Gross Expand harus minimal: 0.300% + 0.05% = 0.350%
SPREAD_TRIGGER_EXPAND = FULL_CYCLE_FEE_PCT + MIN_TARGET_NET_CYCLE_PCT # 0.350%
SPREAD_TRIGGER_CONVERGE = 0.00                                         # Konvergensi sempurna di 0.00%

COOLDOWN_SEC = 8
POLL_INTERVAL_SEC = 2
TICK_LOG_INTERVAL_SEC = 10
# =============================================================

wallet = {
    "USDT": DEFAULT_INITIAL_USDT,
    "PAXG": DEFAULT_INITIAL_PAXG,
    "XAUT": DEFAULT_INITIAL_XAUT
}
total_trades = 0
last_status_print = 0
last_tick_log = 0

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            action TEXT,
            qty REAL,
            paxg_price REAL,
            xaut_price REAL,
            gross_spread REAL,
            net_spread REAL,
            cash_impact REAL,
            paxg_balance REAL,
            xaut_balance REAL,
            usdt_balance REAL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS spread_ticks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            paxg_bid REAL,
            paxg_ask REAL,
            xaut_bid REAL,
            xaut_ask REAL,
            gross_expand REAL,
            gross_unwind REAL,
            status TEXT
        )
    """)
    conn.commit()
    conn.close()

def restore_or_init_wallet():
    global wallet, total_trades
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT id, paxg_balance, xaut_balance, usdt_balance 
        FROM trades 
        ORDER BY id DESC 
        LIMIT 1
    """)
    last_row = cursor.fetchone()
    
    cursor.execute("SELECT COUNT(*) FROM trades")
    total_trades = cursor.fetchone()[0]
    conn.close()

    if last_row:
        last_id, p_bal, x_bal, u_bal = last_row
        wallet["PAXG"] = float(p_bal)
        wallet["XAUT"] = float(x_bal)
        wallet["USDT"] = float(u_bal)
        print(f"🔄 [STATE RECOVERED] State dipulihkan dari Trade ID #{last_id}:")
        print(f"   Saldo: PAXG: {wallet['PAXG']:.2f} oz | XAUT: {wallet['XAUT']:.2f} oz | USDT: ${wallet['USDT']:.2f}")
    else:
        print(f"✨ [STATE INITIALIZED] Database baru, inisialisasi default:")
        print(f"   Saldo: PAXG: {wallet['PAXG']:.2f} oz | XAUT: {wallet['XAUT']:.2f} oz | USDT: ${wallet['USDT']:.2f}")

def log_trade(action, qty, p_price, x_price, gross_s, net_s, cash, p_bal, x_bal, u_bal):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO trades (action, qty, paxg_price, xaut_price, gross_spread, net_spread, cash_impact, paxg_balance, xaut_balance, usdt_balance)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (action, qty, p_price, x_price, gross_s, net_s, cash, p_bal, x_bal, u_bal))
    conn.commit()
    conn.close()

def log_tick(p_bid, p_ask, x_bid, x_ask, g_exp, g_unw, status):
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO spread_ticks (paxg_bid, paxg_ask, xaut_bid, xaut_ask, gross_expand, gross_unwind, status)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (p_bid, p_ask, x_bid, x_ask, g_exp, g_unw, status))
    conn.commit()
    conn.close()

def get_vwap(depth_levels, target_qty):
    accumulated_qty = 0.0
    accumulated_cost = 0.0
    for price_str, qty_str in depth_levels:
        price = float(price_str)
        qty = float(qty_str)
        fill = min(qty, target_qty - accumulated_qty)
        accumulated_cost += fill * price
        accumulated_qty += fill
        if accumulated_qty >= target_qty:
            return accumulated_cost / target_qty
    return None

def run():
    global total_trades, last_status_print, last_tick_log
    init_db()
    restore_or_init_wallet()
    
    print("=== ENGINE DUAL-SIDED ARBITRAGE (4-LEG AUDITED & STATS LOGGER) ===")
    print(f"Audited 4-Leg Fee: {FULL_CYCLE_FEE_PCT:.3f}% | Trigger Expand: >=+{SPREAD_TRIGGER_EXPAND:.3f}%")

    while True:
        try:
            now = time.time()
            paxg_depth = requests.get('https://api.binance.com/api/v3/depth?symbol=PAXGUSDT&limit=15', timeout=2).json()
            xaut_depth = requests.get('https://api.binance.com/api/v3/depth?symbol=XAUTUSDT&limit=15', timeout=2).json()

            paxg_bids = paxg_depth.get('bids', [])
            paxg_asks = paxg_depth.get('asks', [])
            xaut_bids = xaut_depth.get('bids', [])
            xaut_asks = xaut_depth.get('asks', [])

            t = time.strftime('%H:%M:%S')

            if not all([paxg_bids, paxg_asks, xaut_bids, xaut_asks]):
                time.sleep(POLL_INTERVAL_SEC)
                continue

            # VWAP Execution Prices
            paxg_sell_vwap = get_vwap(paxg_bids, TRADE_LOT_OZ) # Kaki 1 (Expand)
            xaut_buy_vwap = get_vwap(xaut_asks, TRADE_LOT_OZ)  # Kaki 2 (Expand)
            xaut_sell_vwap = get_vwap(xaut_bids, TRADE_LOT_OZ) # Kaki 3 (Unwind)
            paxg_buy_vwap = get_vwap(paxg_asks, TRADE_LOT_OZ)  # Kaki 4 (Unwind)

            if not all([paxg_sell_vwap, xaut_buy_vwap, xaut_sell_vwap, paxg_buy_vwap]):
                time.sleep(POLL_INTERVAL_SEC)
                continue

            # Gross Spread Expand: Jual PAXG, Beli XAUT
            gross_expand = ((paxg_sell_vwap - xaut_buy_vwap) / xaut_buy_vwap) * 100
            
            # Gross Spread Unwind: Jual XAUT, Beli PAXG
            # Dihitung sebagai selisih harga saat mengembalikan posisi (negatif jika PAXG masih lebih mahal)
            gross_unwind = ((xaut_sell_vwap - paxg_buy_vwap) / paxg_buy_vwap) * 100

            # Catat telemetry tick ke database setiap 10 detik
            if now - last_tick_log >= TICK_LOG_INTERVAL_SEC:
                status_curr = "CAP_FULL" if wallet["XAUT"] >= MAX_EXPOSURE_OZ else "READY_EXPAND"
                log_tick(paxg_sell_vwap, paxg_buy_vwap, xaut_sell_vwap, xaut_buy_vwap, gross_expand, gross_unwind, status_curr)
                last_tick_log = now

            # KONDISI A: EKSPANSI SPREAD (Wajib lolos beban 4-Kaki)
            if gross_expand >= SPREAD_TRIGGER_EXPAND:
                if wallet["PAXG"] >= TRADE_LOT_OZ and (wallet["XAUT"] + TRADE_LOT_OZ) <= MAX_EXPOSURE_OZ:
                    total_trades += 1
                    rev_paxg = TRADE_LOT_OZ * paxg_sell_vwap * (1 - TAKER_FEE_RATE)
                    cost_xaut = TRADE_LOT_OZ * xaut_buy_vwap * (1 + TAKER_FEE_RATE)
                    net_cash = rev_paxg - cost_xaut

                    wallet["PAXG"] -= TRADE_LOT_OZ
                    wallet["XAUT"] += TRADE_LOT_OZ
                    wallet["USDT"] += net_cash

                    log_trade("EXPAND_SELL_PAXG_BUY_XAUT", TRADE_LOT_OZ, paxg_sell_vwap, xaut_buy_vwap,
                              gross_expand, gross_expand - (TAKER_FEE_RATE * 2 * 100), net_cash, 
                              wallet["PAXG"], wallet["XAUT"], wallet["USDT"])

                    print(f"⚡ [{t}] [FILL #{total_trades} - EKSPANSI (4-LEG VALID)] Kas +${net_cash:.2f} | PAXG: {wallet['PAXG']:.2f} | XAUT: {wallet['XAUT']:.2f} | USDT: ${wallet['USDT']:.2f}")
                    time.sleep(COOLDOWN_SEC)
                    continue
                else:
                    if now - last_status_print > 30:
                        print(f"[{t}] ⏳ [STANDBY / CAP FULL] Spread Expand: +{gross_expand:.3f}% | Spread Unwind: {gross_unwind:+.3f}% | Dompet: XAUT {wallet['XAUT']:.2f} oz, USDT: ${wallet['USDT']:.2f}")
                        last_status_print = now

            # KONDISI B: KONVERGENSI SPREAD (UNWIND)
            elif gross_expand <= SPREAD_TRIGGER_CONVERGE and wallet["XAUT"] >= TRADE_LOT_OZ:
                total_trades += 1
                rev_xaut = TRADE_LOT_OZ * xaut_sell_vwap * (1 - TAKER_FEE_RATE)
                cost_paxg = TRADE_LOT_OZ * paxg_buy_vwap * (1 + TAKER_FEE_RATE)
                net_cash = rev_xaut - cost_paxg

                wallet["XAUT"] -= TRADE_LOT_OZ
                wallet["PAXG"] += TRADE_LOT_OZ
                wallet["USDT"] += net_cash

                log_trade("UNWIND_SELL_XAUT_BUY_PAXG", TRADE_LOT_OZ, paxg_buy_vwap, xaut_sell_vwap,
                          gross_expand, 0.0, net_cash, wallet["PAXG"], wallet["XAUT"], wallet["USDT"])

                print(f"🔄 [{t}] [FILL #{total_trades} - UNWIND] Kas {net_cash:+.2f} USDT | PAXG: {wallet['PAXG']:.2f} | XAUT: {wallet['XAUT']:.2f} | USDT: ${wallet['USDT']:.2f}")
                time.sleep(COOLDOWN_SEC)
                continue

            else:
                if now - last_status_print > 30:
                    print(f"[{t}] ⏳ [MONITORING] Spread Expand: +{gross_expand:.3f}% (Need >={SPREAD_TRIGGER_EXPAND:.3f}%) | Unwind: {gross_unwind:+.3f}%")
                    last_status_print = now

        except Exception as e:
            print(f"Loop error: {e}")

        time.sleep(POLL_INTERVAL_SEC)

if __name__ == '__main__':
    run()
