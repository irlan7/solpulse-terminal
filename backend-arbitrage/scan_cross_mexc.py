import requests

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def get_binance_spot_book(symbol):
    url = f"https://api.binance.com/api/v3/depth?symbol={symbol}&limit=5"
    try:
        res = requests.get(url, headers=HEADERS, timeout=5).json()
        asks = res.get('asks', [])
        if not asks:
            return None, 0
        best_ask = float(asks[0][0])
        depth_usdt = sum(float(p) * float(q) for p, q in asks)
        return best_ask, depth_usdt
    except:
        return None, 0

def get_mexc_futures_book(symbol):
    url = f"https://contract.mexc.com/api/v1/contract/depth/{symbol}"
    try:
        res = requests.get(url, headers=HEADERS, timeout=5).json()
        if res.get('success') and 'data' in res:
            bids = res['data'].get('bids', [])
            if not bids:
                return None, 0
            best_bid = float(bids[0][0])
            depth_usdt = sum(float(b[0]) * float(b[1]) for b in bids[:5])
            return best_bid, depth_usdt
    except:
        pass
    return None, 0

def scan_cross_exchange():
    print("\n" + "=" * 90)
    print("AUDIT ARBITRASE LINTAS BURSA: SPOT BINANCE -> FUTURES MEXC")
    print("Memeriksa Spread Funding Rate, Kedalaman Order Book & Proteksi Slippage")
    print("=" * 90)

    # 1. Ambil data Ticker & Funding Rate seluruh koin dari MEXC Futures
    try:
        mexc_res = requests.get("https://contract.mexc.com/api/v1/contract/ticker", headers=HEADERS, timeout=10).json()
        if not mexc_res.get('success'):
            print("Gagal membaca respons dari server MEXC.")
            return
        mexc_tickers = mexc_res.get('data', [])
    except Exception as e:
        print(f"Error koneksi MEXC API: {e}")
        return

    # 2. Ambil pair Spot Binance yang aktif diperdagangkan
    try:
        b_info = requests.get("https://api.binance.com/api/v3/exchangeInfo", headers=HEADERS, timeout=10).json()
        binance_symbols = {s['symbol'] for s in b_info['symbols'] if s['status'] == 'TRADING' and s['quoteAsset'] == 'USDT'}
    except Exception as e:
        print(f"Error koneksi Binance API: {e}")
        return

    candidates = []

    for item in mexc_tickers:
        mexc_sym = item.get('symbol', '') # Format: BTC_USDT
        raw_sym = mexc_sym.replace("_", "") # Format: BTCUSDT
        
        if not raw_sym.endswith("USDT") or raw_sym not in binance_symbols:
            continue
            
        rate = float(item.get('fundingRate', 0))
        
        # Saring koin dengan suku bunga pendanaan >= +0.0200% per settlement
        if rate >= 0.0002:
            binance_ask, b_depth = get_binance_spot_book(raw_sym)
            mexc_bid, m_depth = get_mexc_futures_book(mexc_sym)
            
            if not binance_ask or not mexc_bid:
                continue
                
            # Hitung Basis Masuk: (Bid MEXC - Ask Binance) / Ask Binance
            basis_pct = ((mexc_bid - binance_ask) / binance_ask) * 100
            
            # Saring likuiditas minimal $500 di antrean teratas
            is_liquid = (b_depth >= 500 and m_depth >= 500)
            
            candidates.append({
                "symbol": raw_sym,
                "mexc_symbol": mexc_sym,
                "rate_pct": rate * 100,
                "basis_pct": basis_pct,
                "b_ask": binance_ask,
                "m_bid": mexc_bid,
                "b_depth": b_depth,
                "m_depth": m_depth,
                "is_liquid": is_liquid
            })

    candidates.sort(key=lambda x: x['rate_pct'], reverse=True)

    if not candidates:
        print("Saat ini belum ada koin di MEXC dengan rate >= +0.0200% yang aktif terdaftar di Spot Binance.")
    else:
        print(f"{'Pair':<12} | {'MEXC Rate':<10} | {'Basis Masuk':<12} | {'Depth Binance':<14} | {'Depth MEXC':<14} | {'Status Risiko'}")
        print("-" * 90)
        for c in candidates[:10]:
            status = "AMAN (Likuid)" if (c['is_liquid'] and c['basis_pct'] >= -0.08) else "WASPADA SLIPPAGE"
            print(f"{c['symbol']:<12} | +{c['rate_pct']:<8.4f}% | {c['basis_pct']:+8.4f}%  | ${c['b_depth']:<13.1f} | ${c['m_depth']:<13.1f} | {status}")

    print("=" * 90 + "\n")

if __name__ == "__main__":
    scan_cross_exchange()
