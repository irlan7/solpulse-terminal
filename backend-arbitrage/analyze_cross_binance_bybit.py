import requests
import time
from datetime import datetime

# 1. Fetch Binance 1m Klines
def get_binance_klines(symbol="XAUTUSDT", total_candles=3000):
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval=1m&limit=1000"
    all_data = {}
    end_time = int(time.time() * 1000)
    current_start = end_time - (total_candles * 60 * 1000)
    
    while current_start < end_time:
        res = requests.get(f"{url}&startTime={current_start}", timeout=10).json()
        if not isinstance(res, list) or not res:
            break
        for k in res:
            all_data[k[0]] = float(k[4]) # close price
        current_start = max(all_data.keys()) + 60000
        time.sleep(0.1)
    return all_data

# 2. Fetch Bybit v5 1m Klines (XAUTUSDT)
def get_bybit_klines(symbol="XAUTUSDT", total_candles=3000):
    url = "https://api.bybit.com/v5/market/kline"
    all_data = {}
    end_time = int(time.time() * 1000)
    current_start = end_time - (total_candles * 60 * 1000)
    
    # Bybit API v5 pagination (default descends from 'end' or queries between start and end)
    cursor_time = current_start
    while cursor_time < end_time:
        window_end = min(cursor_time + (1000 * 60 * 1000), end_time)
        params = {
            "category": "spot",
            "symbol": symbol,
            "interval": "1",
            "start": cursor_time,
            "end": window_end,
            "limit": 1000
        }
        res = requests.get(url, params=params, timeout=10).json()
        result_list = res.get("result", {}).get("list", [])
        if not result_list:
            break
        for k in result_list:
            all_data[int(k[0])] = float(k[4])
        cursor_time = window_end + 60000
        time.sleep(0.1)
    return all_data

print("Mengunduh data historis XAUT/USDT (1-Menit)...")
print("1. Mengambil dari Binance...")
binance_data = get_binance_klines("XAUTUSDT", 4000)
print(f"   Terkumpul: {len(binance_data)} baris.")

print("2. Mengambil dari Bybit...")
bybit_data = get_bybit_klines("XAUTUSDT", 4000)
print(f"   Terkumpul: {len(bybit_data)} baris.")

common_ts = sorted(list(set(binance_data.keys()) & set(bybit_data.keys())))

if not common_ts:
    print("[!] Timestamp tidak beririsan atau data belum masuk.")
    exit()

max_arb_spreads = []
for ts in common_ts:
    p_bin = binance_data[ts]
    p_byb = bybit_data[ts]
    
    s_byb_higher = ((p_byb - p_bin) / p_bin) * 100
    s_bin_higher = ((p_bin - p_byb) / p_byb) * 100
    max_arb_spreads.append(max(s_byb_higher, s_bin_higher))

n = len(common_ts)
t_start = datetime.fromtimestamp(common_ts[0] / 1000).strftime('%Y-%m-%d %H:%M:%S')
t_end = datetime.fromtimestamp(common_ts[-1] / 1000).strftime('%Y-%m-%d %H:%M:%S')

profitable_candles_gross_025 = sum(1 for s in max_arb_spreads if s >= 0.25)
profitable_candles_gross_035 = sum(1 for s in max_arb_spreads if s >= 0.35)
profitable_candles_gross_050 = sum(1 for s in max_arb_spreads if s >= 0.50)

print("\n" + "=" * 60)
print(f"HASIL ANALISIS HISTORIS ARBITRASE BINANCE VS BYBIT (XAUT/USDT)")
print(f"Observasi: {n} Menit (~{n/1440:.1f} Hari) | {t_start} s.d {t_end}")
print("=" * 60)

print("\n--- DISTRIBUSI SPREAD KOTOR TERTINGGI DUA ARAH ---")
print(f"Spread Rata-Rata : {sum(max_arb_spreads)/n:+.3f}%")
print(f"Spread Maksimum  : {max(max_arb_spreads):+.3f}%")

print("\n--- PELUANG EKSEKUSI PROFITABEL (BIAYA 2-KAKI: 0.175%) ---")
print(f"Spread >= +0.25% (Net Margin ~+0.075%): {profitable_candles_gross_025} menit ({profitable_candles_gross_025/n*100:.2f}%)")
print(f"Spread >= +0.35% (Net Margin ~+0.175%): {profitable_candles_gross_035} menit ({profitable_candles_gross_035/n*100:.2f}%)")
print(f"Spread >= +0.50% (Net Margin ~+0.325%): {profitable_candles_gross_050} menit ({profitable_candles_gross_050/n*100:.2f}%)")
print("=" * 60)
