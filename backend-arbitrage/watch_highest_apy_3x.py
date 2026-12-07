import requests
from datetime import datetime

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
}

def scan_highest_yield_3x():
    print("Mengambil data funding rate dari Binance, MEXC, Bitget, dan OKX...")
    
    # 1. Binance Futures
    try:
        b_res = requests.get("https://fapi.binance.com/fapi/v1/premiumIndex", headers=HEADERS, timeout=10).json()
    except:
        b_res = []

    # 2. MEXC Contract
    try:
        m_raw = requests.get("https://contract.mexc.com/api/v1/contract/ticker", headers=HEADERS, timeout=10).json()
        m_res = m_raw.get('data', []) if m_raw.get('success') else []
    except:
        m_res = []

    # 3. Bitget Futures
    try:
        bg_raw = requests.get("https://api.bitget.com/api/v2/mix/market/tickers?productType=USDT-FUTURES", headers=HEADERS, timeout=10).json()
        bg_res = bg_raw.get('data', []) if bg_raw.get('code') == '00000' else []
    except:
        bg_res = []

    # 4. OKX Perpetual Swaps (USDT-M)
    try:
        # Ambil instrumen swap aktif USDT di OKX
        okx_raw = requests.get("https://www.okx.com/api/v5/public/funding-rate-history?instId=BTC-USDT-SWAP", headers=HEADERS, timeout=10)
        # Endpoint bulk tickers OKX untuk SWAP
        okx_tickers = requests.get("https://www.okx.com/api/v5/market/tickers?instType=SWAP", headers=HEADERS, timeout=10).json()
        okx_list = okx_tickers.get('data', []) if okx_tickers.get('code') == '0' else []
    except:
        okx_list = []

    pool = []

    # Filter Binance
    for item in b_res:
        sym = item.get('symbol', '')
        if sym.endswith("USDT"):
            rate = float(item.get('lastFundingRate', 0))
            if rate >= 0.0003:
                pool.append({"cex": "Binance", "pair": sym, "rate": rate})

    # Filter MEXC
    for item in m_res:
        sym = item.get('symbol', '').replace('_', '')
        if sym.endswith("USDT"):
            rate = float(item.get('fundingRate', 0))
            if rate >= 0.0003:
                pool.append({"cex": "MEXC", "pair": sym, "rate": rate})

    # Filter Bitget
    for item in bg_res:
        sym = item.get('symbol', '')
        if sym.endswith("USDT"):
            rate = float(item.get('fundingRate', 0))
            if rate >= 0.0003:
                pool.append({"cex": "Bitget", "pair": sym, "rate": rate})

    # Filter OKX (ambil via funding-rate bulk atau ticker swap)
    # OKX menyediakan funding rate di endpoint funding-rate spesifik; jika bulk, kita ambil tickers dengan rate
    try:
        okx_fund = requests.get("https://www.okx.com/api/v5/public/funding-rate?instId=STORJ-USDT-SWAP", headers=HEADERS, timeout=5).json()
        if okx_fund.get('code') == '0' and okx_fund.get('data'):
            rate = float(okx_fund['data'][0].get('fundingRate', 0))
            if rate >= 0.0003:
                pool.append({"cex": "OKX", "pair": "STORJUSDT", "rate": rate})
    except:
        pass

    # Urutkan berdasarkan suku bunga tertinggi
    pool.sort(key=lambda x: x['rate'], reverse=True)

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    print("\n" + "=" * 92)
    print(f"[{now}] KLASTER BESAR FUNDING RATE TERTINGGI 3X SEHARI (BINANCE, MEXC, BITGET, OKX)")
    print("=" * 92)
    print(f"{'Ranking':<8} | {'Bursa (CEX)':<12} | {'Pair':<16} | {'Rate per 8-Jam':<16} | {'Proyeksi Net APY'}")
    print("-" * 92)

    for i, c in enumerate(pool[:12], start=1):
        rate_pct = c['rate'] * 100
        daily_gross = rate_pct * 3
        net_apr = (daily_gross * 365 * 0.5) * 0.7
        print(f"#{i:<7} | {c['cex']:<12} | {c['pair']:<16} | +{rate_pct:<14.4f}% | +{net_apr:<.2f}%")
    print("=" * 92 + "\n")

if __name__ == "__main__":
    scan_highest_yield_3x()
