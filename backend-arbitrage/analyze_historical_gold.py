import requests
import time
from datetime import datetime

def fetch_klines(symbol, interval="1m", limit=1000, start_time=None):
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval={interval}&limit={limit}"
    if start_time:
        url += f"&startTime={start_time}"
    res = requests.get(url, timeout=10)
    data = res.json()
    if not isinstance(data, list):
        return []
    # Kembalikan dict {timestamp_ms: close_price}
    return {k[0]: float(k[4]) for k in data}

def get_historical_series(symbol, total_candles=4500):
    all_data = {}
    end_time = int(time.time() * 1000)
    start_time = end_time - (total_candles * 60 * 1000)
    
    current_start = start_time
    while current_start < end_time:
        chunk = fetch_klines(symbol, interval="1m", limit=1000, start_time=current_start)
        if not chunk:
            break
        all_data.update(chunk)
        last_ts = max(chunk.keys())
        current_start = last_ts + 60000
        time.sleep(0.15)
    return all_data

print("Mengunduh data historis candlestick 1-menit dari Binance...")

print("1. Mengambil riwayat PAXG/USDT...")
paxg_data = get_historical_series("PAXGUSDT", total_candles=4500)

print("2. Mengambil riwayat XAUT/USDT...")
xaut_data = get_historical_series("XAUTUSDT", total_candles=4500)

# Cari timestamp yang beririsan di kedua pasangan
common_ts = sorted(list(set(paxg_data.keys()) & set(xaut_data.keys())))

if not common_ts:
    print("[!] Data historis tidak ditemukan atau timestamp tidak cocok.")
    exit()

spreads = []
for ts in common_ts:
    p_close = paxg_data[ts]
    x_close = xaut_data[ts]
    # Spread formula: ((PAXG - XAUT) / XAUT) * 100
    spread = ((p_close - x_close) / x_close) * 100
    spreads.append(spread)

spreads_sorted = sorted(spreads)
n = len(spreads)

def get_percentile(sorted_list, pct):
    idx = int(len(sorted_list) * pct)
    return sorted_list[min(idx, len(sorted_list) - 1)]

min_s = spreads_sorted[0]
q25_s = get_percentile(spreads_sorted, 0.25)
med_s = get_percentile(spreads_sorted, 0.50)
q75_s = get_percentile(spreads_sorted, 0.75)
max_s = spreads_sorted[-1]
avg_s = sum(spreads) / n

t_start = datetime.fromtimestamp(common_ts[0] / 1000).strftime('%Y-%m-%d %H:%M:%S')
t_end = datetime.fromtimestamp(common_ts[-1] / 1000).strftime('%Y-%m-%d %H:%M:%S')

count_expand = sum(1 for s in spreads if s >= 0.35)
count_unwind = sum(1 for s in spreads if s <= 0.02)
count_negative = sum(1 for s in spreads if s <= 0.00)

print("\n" + "=" * 55)
print(f"HASIL ANALISIS HISTORIS DARI {n} MENIT OBSERVASI (~{n/1440:.1f} HARI)")
print("=" * 55)
print(f"Rentang Waktu   : {t_start} s.d. {t_end}")
print("\n--- DISTRIBUSI SPREAD (PAXG vs XAUT) ---")
print(f"Minimum Spread  : {min_s:+.3f}%")
print(f"Kuartil 25%     : {q25_s:+.3f}%")
print(f"Median Spread   : {med_s:+.3f}%")
print(f"Rata-rata Spread: {avg_s:+.3f}%")
print(f"Kuartil 75%     : {q75_s:+.3f}%")
print(f"Maksimum Spread : {max_s:+.3f}%")

print("\n--- KELAYAKAN TRIGGER ARBITRASE (4-LEG AUDIT) ---")
print(f"Peluang Expand (Spread >= +0.35%): {count_expand} menit ({count_expand / n * 100:.2f}%)")
print(f"Peluang Unwind (Spread <= +0.02%): {count_unwind} menit ({count_unwind / n * 100:.2f}%)")
print(f"Peluang Inversi (Spread <=  0.00%): {count_negative} menit ({count_negative / n * 100:.2f}%)")
print("=" * 55)
