import requests
import time
from datetime import datetime

def check_paired_funding():
    # 1. Ambil daftar simbol Spot Binance yang aktif
    spot_info = requests.get("https://api.binance.com/api/v3/exchangeInfo", timeout=10).json()
    spot_symbols = {s['symbol'] for s in spot_info.get('symbols', []) if s['status'] == 'TRADING'}

    # 2. Ambil data Funding Rate Futures
    fapi_url = "https://fapi.binance.com/fapi/v1/premiumIndex"
    fapi_res = requests.get(fapi_url, timeout=10).json()
    
    if not isinstance(fapi_res, list):
        print("[!] Gagal mengambil data Futures.")
        return

    valid_pairs = []
    for item in fapi_res:
        symbol = item['symbol']
        
        # Syarat mutlak: wajib ada di Spot dan di Futures
        if symbol in spot_symbols and symbol.endswith("USDT"):
            rate = float(item['lastFundingRate'])
            mark_p = float(item['markPrice'])
            next_ts = int(item['nextFundingTime'])
            
            # Hitung waktu tersisa
            time_left_sec = max(0, int((next_ts - (time.time() * 1000)) / 1000))
            hours = time_left_sec // 3600
            mins = (time_left_sec % 3600) // 60
            
            rate_pct = rate * 100
            apr_pct = rate * 3 * 365 * 100
            
            valid_pairs.append({
                "symbol": symbol,
                "mark_price": mark_p,
                "rate_pct": rate_pct,
                "apr_pct": apr_pct,
                "next_payout": f"{hours:02d}j {mins:02d}m"
            })

    # Urutkan dari funding rate positif tertinggi
    valid_pairs_sorted = sorted(valid_pairs, key=lambda x: x['apr_pct'], reverse=True)

    print("=" * 80)
    print(f"PELUANG SPOT-FUTURES CASH & CARRY TERVERIFIKASI (BINANCE)")
    print(f"Waktu: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} WIB | Pasangan Spot Valid: {len(valid_pairs)} Pasang")
    print("=" * 80)
    print(f"{'No':<3} | {'Symbol':<14} | {'Harga':<12} | {'Rate 8-Jam':<12} | {'Proyeksi APR':<14} | {'Next Payout':<10}")
    print("-" * 80)

    for i, p in enumerate(valid_pairs_sorted[:10], 1):
        print(f"{i:<3} | {p['symbol']:<14} | ${p['mark_price']:<11.4f} | {p['rate_pct']:+.4f}%{'':<4} | {p['apr_pct']:+.2f}%{'':<6} | {p['next_payout']:<10}")
    print("=" * 80)

if __name__ == "__main__":
    check_paired_funding()
