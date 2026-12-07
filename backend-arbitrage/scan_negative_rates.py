import requests
from datetime import datetime

HEADERS = {"User-Agent": "Mozilla/5.0"}

def scan_negative():
    print("Memindai koin dengan Funding Rate Negatif di Binance, MEXC, dan Bitget...")
    
    # 1. Binance
    try:
        b_res = requests.get("https://fapi.binance.com/fapi/v1/premiumIndex", headers=HEADERS, timeout=10).json()
    except:
        b_res = []

    # 2. MEXC
    try:
        m_raw = requests.get("https://contract.mexc.com/api/v1/contract/ticker", headers=HEADERS, timeout=10).json()
        m_res = m_raw.get('data', []) if m_raw.get('success') else []
    except:
        m_res = []

    # 3. Bitget
    try:
        bg_raw = requests.get("https://api.bitget.com/api/v2/mix/market/tickers?productType=USDT-FUTURES", headers=HEADERS, timeout=10).json()
        bg_res = bg_raw.get('data', []) if bg_raw.get('code') == '00000' else []
    except:
        bg_res = []

    negatives = []

    for item in b_res:
        sym = item.get('symbol', '')
        if sym.endswith("USDT"):
            rate = float(item.get('lastFundingRate', 0))
            if rate < 0:
                negatives.append({"cex": "Binance", "pair": sym, "rate": rate})

    for item in m_res:
        sym = item.get('symbol', '').replace('_', '')
        if sym.endswith("USDT"):
            rate = float(item.get('fundingRate', 0))
            if rate < 0:
                negatives.append({"cex": "MEXC", "pair": sym, "rate": rate})

    for item in bg_res:
        sym = item.get('symbol', '')
        if sym.endswith("USDT"):
            rate = float(item.get('fundingRate', 0))
            if rate < 0:
                negatives.append({"cex": "Bitget", "pair": sym, "rate": rate})

    negatives.sort(key=lambda x: x['rate']) # Dari yang paling minus

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print("\n" + "=" * 90)
    print(f"[{now}] DAFTAR KOIN DENGAN FUNDING RATE NEGATIF TERDALAM")
    print("=" * 90)
    print(f"{'Ranking':<8} | {'Bursa':<12} | {'Pair':<16} | {'Rate per 8-Jam':<16} | {'Penerima Bunga'}")
    print("-" * 90)

    for i, c in enumerate(negatives[:10], start=1):
        rate_pct = c['rate'] * 100
        print(f"#{i:<7} | {c['cex']:<12} | {c['pair']:<16} | {rate_pct:<15.4f}% | POSISI LONG")

    if not negatives:
        print("Saat ini tidak ada koin dengan funding rate negatif.")
    print("=" * 90 + "\n")

if __name__ == "__main__":
    scan_negative()
