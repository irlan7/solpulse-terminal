import requests
import time
from datetime import datetime

SYMBOL = "FDUSDUSDT"
BUY_TARGET = 0.9977
SELL_TARGET = 0.9985
ORDER_QTY = 1000.0
INITIAL_USDT = 5000.0

def fetch_historical_klines(symbol, total_candles=4500):
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval=1m&limit=1000"
    all_candles = []
    end_time = int(time.time() * 1000)
    start_time = end_time - (total_candles * 60 * 1000)
    
    current_start = start_time
    while current_start < end_time:
        res = requests.get(f"{url}&startTime={current_start}", timeout=10).json()
        if not isinstance(res, list) or not res:
            break
        for k in res:
            # k[0]: open_time, k[2]: high, k[3]: low, k[4]: close
            all_candles.append({
                "ts": int(k[0]),
                "high": float(k[2]),
                "low": float(k[3]),
                "close": float(k[4])
            })
        current_start = all_candles[-1]["ts"] + 60000
        time.sleep(0.1)
    return all_candles

print(f"Mengunduh data historis 1-menit {SYMBOL} dari Binance...")
candles = fetch_historical_klines(SYMBOL, 4500)
n = len(candles)

if not candles:
    print("[!] Gagal menarik data.")
    exit()

t_start = datetime.fromtimestamp(candles[0]["ts"] / 1000).strftime('%Y-%m-%d %H:%M:%S')
t_end = datetime.fromtimestamp(candles[-1]["ts"] / 1000).strftime('%Y-%m-%d %H:%M:%S')

# Simulasi Mesin Maker
usdt_bal = INITIAL_USDT
fdusd_bal = 0.0
state = "BUY"
completed_cycles = 0
total_buy_orders = 0
total_sell_orders = 0
trade_history = []

for c in candles:
    ts_str = datetime.fromtimestamp(c["ts"] / 1000).strftime('%Y-%m-%d %H:%M:%S')
    
    if state == "BUY":
        # Limit buy di 0.9977 terisi jika harga terendah lilin menyentuh atau melewati 0.9977
        if c["low"] <= BUY_TARGET:
            cost = ORDER_QTY * BUY_TARGET
            if usdt_bal >= cost:
                usdt_bal -= cost
                fdusd_bal += ORDER_QTY
                state = "SELL"
                total_buy_orders += 1
                trade_history.append((ts_str, "BUY", BUY_TARGET, usdt_bal))
                
    elif state == "SELL":
        # Limit sell di 0.9985 terisi jika harga tertinggi lilin menyentuh atau melewati 0.9985
        if c["high"] >= SELL_TARGET:
            revenue = ORDER_QTY * SELL_TARGET
            fdusd_bal -= ORDER_QTY
            usdt_bal += revenue
            state = "BUY"
            total_sell_orders += 1
            completed_cycles += 1
            trade_history.append((ts_str, "SELL", SELL_TARGET, usdt_bal))

total_profit_usdt = (completed_cycles * (SELL_TARGET - BUY_TARGET) * ORDER_QTY)
current_portfolio_value = usdt_bal + (fdusd_bal * candles[-1]["close"])
net_roi_pct = ((current_portfolio_value - INITIAL_USDT) / INITIAL_USDT) * 100

print("\n" + "=" * 60)
print(f"HASIL BACKTEST STRATEGI RANGE-MAKER (FDUSD/USDT)")
print(f"Periode Observasi : {n} Menit (~{n/1440:.1f} Hari)")
print(f"Rentang Waktu     : {t_start} s.d. {t_end}")
print("=" * 60)
print(f"Target Beli (Maker) : <= ${BUY_TARGET:.4f}")
print(f"Target Jual (Maker) : >= ${SELL_TARGET:.4f}")
print(f"Ukuran Lot per Order: {ORDER_QTY:.0f} FDUSD (~${ORDER_QTY * BUY_TARGET:.2f} USDT)")
print("-" * 60)
print(f"Total Order Beli Terisi  : {total_buy_orders} kali")
print(f"Total Order Jual Terisi  : {total_sell_orders} kali")
print(f"Siklus Selesai Penuh     : {completed_cycles} siklus")
print(f"Status Posisi Terakhir   : Menunggu {state} (FDUSD: {fdusd_bal:.0f})")
print(f"Profit Kas Terkunci      : +${total_profit_usdt:.2f} USDT")
print(f"Nilai Akhir Portofolio   : ${current_portfolio_value:.2f} USDT")
print(f"Return on Capital (ROI)  : {net_roi_pct:+.3f}%")
print("=" * 60)

if trade_history:
    print("\n5 Eksekusi Transaksi Terakhir:")
    for t in trade_history[-5:]:
        print(f"[{t[0]}] {t[1]:<4} @ ${t[2]:.4f} | Sisa Kas USDT: ${t[3]:.2f}")
