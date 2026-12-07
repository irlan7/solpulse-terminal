import requests
import time
from datetime import datetime

def get_funding_opportunities():
    # 1. Tarik seluruh data funding rate terkini dari Binance Futures (fapi)
    url = "https://fapi.binance.com/fapi/v1/premiumIndex"
    res = requests.get(url, timeout=10).json()
    
    if not isinstance(res, list):
        print("[!] Gagal mengambil data dari Binance Futures API.")
        return

    # Filter hanya pasangan USDT
    opps = []
    for item in res:
        symbol = item['symbol']
        if not symbol.endswith("USDT"):
            continue
            
        rate = float(item['lastFundingRate'])
        next_time_ms = int(item['nextFundingTime'])
        mark_price = float(item['markPrice'])
        
        # Hitung Annualized APR (asumsi 3x per hari, 365 hari = 1095x)
        apr_pct = rate * 3 * 365 * 100
        
        # Hitung sisa waktu hingga pembayaran berikutnya
        time_left_sec = max(0, int((next_time_ms - (time.time() * 1000)) / 1000))
        hours = time_left_sec // 3600
        mins = (time_left_sec % 3600) // 60
        
        opps.append({
            "symbol": symbol,
            "rate": rate,
            "rate_pct": rate * 100,
            "apr_pct": apr_pct,
            "mark_price": mark_price,
            "time_left": f"{hours:02d}j {mins:02d}m"
        })

    # Urutkan berdasarkan APR tertinggi
    opps_sorted = sorted(opps, key=lambda x: x['apr_pct'], reverse=True)

    print("=" * 80)
    print(f"TOP 10 PELUANG FUNDING RATE ARBITRASE (BINANCE FUTURES USDT-M)")
    print(f"Waktu Pindai: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} WIB")
    print("=" * 80)
    print(f"{'No':<3} | {'Symbol':<12} | {'Harga Mark':<12} | {'Rate 8-Jam':<12} | {'Proyeksi APR':<14} | {'Next Payout':<10}")
    print("-" * 80)

    for i, o in enumerate(opps_sorted[:10], 1):
        print(f"{i:<3} | {o['symbol']:<12} | ${o['mark_price']:<11.4f} | {o['rate_pct']:+.4f}%{'':<4} | {o['apr_pct']:+.2f}%{'':<6} | {o['time_left']:<10}")
    print("=" * 80)

if __name__ == "__main__":
    get_funding_opportunities()
