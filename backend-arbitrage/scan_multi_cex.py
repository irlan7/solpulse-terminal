import requests
import concurrent.futures

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
}

def fetch_data():
    print("Mengambil data pasar dari Binance, MEXC, dan Bitget...")
    
    # 1. MEXC Contract Tickers
    try:
        mexc_res = requests.get("https://contract.mexc.com/api/v1/contract/ticker", headers=HEADERS, timeout=10).json()
        mexc_data = mexc_res.get('data', []) if mexc_res.get('success') else []
    except:
        mexc_data = []

    # 2. Binance Futures Tickers
    try:
        binance_f_res = requests.get("https://fapi.binance.com/fapi/v1/premiumIndex", headers=HEADERS, timeout=10).json()
    except:
        binance_f_res = []

    # 3. Bitget Futures Tickers
    try:
        bitget_f_res = requests.get("https://api.bitget.com/api/v2/mix/market/tickers?productType=USDT-FUTURES", headers=HEADERS, timeout=10).json()
        bitget_data = bitget_f_res.get('data', []) if bitget_f_res.get('code') == '00000' else []
    except:
        bitget_data = []

    return mexc_data, binance_f_res, bitget_data

def analyze_high_yield(mexc_data, binance_data, bitget_data):
    print("\n" + "=" * 90)
    print("HASIL PEMINDAIAN FUNDING RATE TINGGI (TARGET MINIMAL +0.0300% PER 8 JAM)")
    print("=" * 90)
    print(f"{'Bursa':<10} | {'Pair':<14} | {'Rate per 8-Jam':<16} | {'Gross Harian':<14} | {'Proyeksi Net APY'}")
    print("-" * 90)

    found = 0

    # Cek MEXC
    for item in mexc_data:
        sym = item.get('symbol', '').replace('_', '')
        rate = float(item.get('fundingRate', 0))
        if rate >= 0.0003: # >= +0.0300%
            found += 1
            rate_pct = rate * 100
            daily = rate_pct * 3
            net_apr = (daily * 365 * 0.5) * 0.7
            print(f"{'MEXC':<10} | {sym:<14} | +{rate_pct:<14.4f}% | +{daily:<12.4f}% | +{net_apr:.2f}%")

    # Cek Binance
    for item in binance_data:
        sym = item.get('symbol', '')
        rate = float(item.get('lastFundingRate', 0))
        if rate >= 0.0003:
            found += 1
            rate_pct = rate * 100
            daily = rate_pct * 3
            net_apr = (daily * 365 * 0.5) * 0.7
            print(f"{'Binance':<10} | {sym:<14} | +{rate_pct:<14.4f}% | +{daily:<12.4f}% | +{net_apr:.2f}%")

    # Cek Bitget
    for item in bitget_data:
        sym = item.get('symbol', '')
        rate = float(item.get('fundingRate', 0))
        if rate >= 0.0003:
            found += 1
            rate_pct = rate * 100
            daily = rate_pct * 3
            net_apr = (daily * 365 * 0.5) * 0.7
            print(f"{'Bitget':<10} | {sym:<14} | +{rate_pct:<14.4f}% | +{daily:<12.4f}% | +{net_apr:.2f}%")

    if found == 0:
        print("Tidak ada aset dengan suku bunga >= +0.0300% saat ini di ketiga bursa.")
    print("=" * 90 + "\n")

if __name__ == "__main__":
    mexc, binance, bitget = fetch_data()
    analyze_high_yield(mexc, binance, bitget)
