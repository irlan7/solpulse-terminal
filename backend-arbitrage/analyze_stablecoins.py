import requests
import time
from datetime import datetime

def get_klines(symbol, total_candles=4500):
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

def analyze(symbol, data):
    prices = list(data.values())
    n = len(prices)
    if n == 0:
        return
    
    prices_sorted = sorted(prices)
    min_p = prices_sorted[0]
    max_p = prices_sorted[-1]
    avg_p = sum(prices) / n
    med_p = prices_sorted[n // 2]
    
    # Deviasi dari nilai wajar 1.0000 dalam persen
    max_discount_pct = ((1.0000 - min_p) / 1.0000) * 100
    max_premium_pct = ((max_p - 1.0000) / 1.0000) * 100
    spread_range_pct = ((max_p - min_p) / min_p) * 100
    
    # Hitung waktu deviasi
    discount_005 = sum(1 for p in prices if p <= 0.9995)
    discount_010 = sum(1 for p in prices if p <= 0.9990)
    premium_005 = sum(1 for p in prices if p >= 1.0005)
    premium_010 = sum(1 for p in prices if p >= 1.0010)

    print(f"\n--- ANALISIS PASANGAN: {symbol} ({n} Menit / ~{n/1440:.1f} Hari) ---")
    print(f"Harga Terendah   : ${min_p:.5f} (Diskon: {max_discount_pct:+.3f}%)")
    print(f"Harga Rata-Rata  : ${avg_p:.5f}")
    print(f"Harga Tertinggi  : ${max_p:.5f} (Premi : {max_premium_pct:+.3f}%)")
    print(f"Total Range Gerak: {spread_range_pct:.3f}% (~${(max_p - min_p)*10000:.1f} bps)")
    print(f"Peluang Diskon <= $0.9995 (-0.05%): {discount_005} menit ({discount_005/n*100:.2f}%)")
    print(f"Peluang Diskon <= $0.9990 (-0.10%): {discount_010} menit ({discount_010/n*100:.2f}%)")
    print(f"Peluang Premi  >= $1.0005 (+0.05%): {premium_005} menit ({premium_005/n*100:.2f}%)")
    print(f"Peluang Premi  >= $1.0010 (+0.10%): {premium_010} menit ({premium_010/n*100:.2f}%)")

print("Mengunduh data candlestick 1-menit stablecoin dari Binance...")
usdc_data = get_klines("USDCUSDT", 4500)
fdusd_data = get_klines("FDUSDUSDT", 4500)

analyze("USDC/USDT", usdc_data)
analyze("FDUSD/USDT", fdusd_data)
