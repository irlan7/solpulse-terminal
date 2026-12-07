import requests
import sqlite3
import time
from datetime import datetime

DB_PATH = "/home/ubuntu/quantumdex-arbitrage/arbitrage.db"
SYMBOL = "VELODROMEUSDT"

# --- PARAMETER ATURAN OPERASIONAL LENGKAP ---
MIN_FUNDING_RATE_EXIT = 0.00005   # +0.0050% per 8 jam (Ambang batas minimum bertahan)
MAX_PRICE_SPIKE_PCT = 40.0        # Peringatan darurat jika mark price naik >40% dari harga entri (Risiko Margin)

def init_db_extensions():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    # Tambah kolom exit metadata jika belum ada
    try:
        cur.execute("ALTER TABLE carry_positions ADD COLUMN exit_time TEXT;")
        cur.execute("ALTER TABLE carry_positions ADD COLUMN exit_reason TEXT;")
        cur.execute("ALTER TABLE carry_positions ADD COLUMN net_realized_profit REAL;")
    except sqlite3.OperationalError:
        pass # Kolom sudah ada
    conn.commit()
    conn.close()

def get_live_data():
    s_ticker = requests.get(f"https://api.binance.com/api/v3/ticker/price?symbol={SYMBOL}", timeout=5).json()
    f_prem = requests.get(f"https://fapi.binance.com/fapi/v1/premiumIndex?symbol={SYMBOL}", timeout=5).json()
    
    spot_price = float(s_ticker['price'])
    mark_price = float(f_prem['markPrice'])
    funding_rate = float(f_prem['lastFundingRate'])
    next_funding_ms = int(f_prem['nextFundingTime'])
    
    return spot_price, mark_price, funding_rate, next_funding_ms

def close_position(pos_id, reason, net_profit):
    now_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        UPDATE carry_positions 
        SET status = 'CLOSED', exit_time = ?, exit_reason = ?, net_realized_profit = ?
        WHERE id = ?;
    """, (now_str, reason, net_profit, pos_id))
    conn.commit()
    conn.close()
    print(f"\n[{now_str}] 🚨 POSISI DITUTUP (AUTO-UNWIND) | Alasan: {reason} | Realized PnL: ${net_profit:+.4f} USDT", flush=True)

def run_worker():
    init_db_extensions()
    print(f"=== ENGINE CASH & CARRY AKTIF DENGAN SAFETY GUARD: {SYMBOL} ===", flush=True)
    print(f"Aturan 1: Auto-Unwind jika Rate <= {MIN_FUNDING_RATE_EXIT * 100:.4f}%")
    print(f"Aturan 2: Margin Spike Alert aktif di kenaikan >{MAX_PRICE_SPIKE_PCT:.0f}%")
    print(f"Aturan 3: Settlement otomatis dicatat ke SQLite tiap timestamp payout")
    print("-" * 65, flush=True)

    last_log_time = 0
    target_settlement_ms = None

    while True:
        try:
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            cur.execute("""
                SELECT id, spot_price, futures_price, token_qty, notional_usd, accumulated_funding 
                FROM carry_positions 
                WHERE status = 'ACTIVE' 
                ORDER BY id DESC LIMIT 1;
            """)
            row = cur.fetchone()
            
            if not row:
                print(f"[{datetime.now().strftime('%H:%M:%S')}] Tidak ada posisi aktif di database.", flush=True)
                conn.close()
                time.sleep(15)
                continue

            pos_id, entry_spot, entry_fut, qty, notional, acc_funding = row
            spot_p, mark_p, rate, next_ms = get_live_data()
            
            if target_settlement_ms is None:
                target_settlement_ms = next_ms

            # 1. Kalkulasi PnL Hedged
            spot_pnl = (spot_p - entry_spot) * qty
            fut_pnl = (entry_fut - mark_p) * qty
            net_hedged_pnl = spot_pnl + fut_pnl
            total_net_pnl = net_hedged_pnl + acc_funding

            now_epoch = time.time()
            now_ms = int(now_epoch * 1000)

            # 2. Aturan Settlement Funding Rate
            if now_ms >= target_settlement_ms:
                payout = notional * rate
                acc_funding += payout
                cur.execute("UPDATE carry_positions SET accumulated_funding = ? WHERE id = ?", (acc_funding, pos_id))
                conn.commit()
                print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 💰 [SETTLEMENT] Payout: +${payout:.4f} USDT | Total Akumulasi: +${acc_funding:.4f} USDT", flush=True)
                target_settlement_ms = next_ms

            conn.close()

            # 3. Aturan Auto-Unwind (Funding Rate Drop)
            if rate <= MIN_FUNDING_RATE_EXIT:
                close_position(pos_id, f"Funding rate turun ke {rate*100:+.4f}% (di bawah batas minimum)", total_net_pnl)
                continue

            # 4. Aturan Margin Guard (Price Spike Check)
            price_change_pct = ((mark_p - entry_fut) / entry_fut) * 100
            if price_change_pct >= MAX_PRICE_SPIKE_PCT:
                print(f"\n[⚠️ PERINGATAN MARGIN] Harga Short naik {price_change_pct:+.2f}%. Pastikan saldo margin futures aman!", flush=True)

            # 5. Heartbeat Log (30 Detik Sekali)
            if now_epoch - last_log_time >= 30:
                t_now = datetime.now().strftime('%H:%M:%S')
                time_left = max(0, int((target_settlement_ms - now_ms) / 1000))
                hours = time_left // 3600
                mins = (time_left % 3600) // 60
                secs = time_left % 60
                
                print(f"[{t_now}] Net PnL: {total_net_pnl:+.4f}$ (Hedge: {net_hedged_pnl:+.4f}$ | Fund: +{acc_funding:.4f}$) | Rate: {rate*100:+.4f}% | Next Payout: {hours:02d}h {mins:02d}m {secs:02d}s", flush=True)
                last_log_time = now_epoch

            time.sleep(3)

        except Exception as e:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] [Worker Error]: {e}", flush=True)
            time.sleep(10)

if __name__ == "__main__":
    run_worker()
