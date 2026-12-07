import requests

HEADERS = {"User-Agent": "Mozilla/5.0"}
PAIRS = [("AIN", "AINUSDT", "AIN_USDT"), ("CAP", "CAPUSDT", "CAP_USDT")]

print("\n" + "=" * 80)
print("AUDIT KEDALAMAN BUKU ORDER (TARGET EKSEKUSI $500)")
print("=" * 80)

for token, b_sym, m_sym in PAIRS:
    # 1. Cek Spot MEXC Asks (kita beli di sini)
    m_res = requests.get(f"https://api.mexc.com/api/v3/depth?symbol={b_sym}&limit=5", headers=HEADERS, timeout=5).json()
    m_asks = m_res.get('asks', [])
    m_depth_usd = sum(float(p) * float(q) for p, q in m_asks)
    m_best_ask = float(m_asks[0][0]) if m_asks else 0

    # 2. Cek Futures Binance Bids (kita short di sini)
    b_res = requests.get(f"https://fapi.binance.com/fapi/v1/depth?symbol={b_sym}&limit=5", headers=HEADERS, timeout=5).json()
    b_bids = b_res.get('bids', [])
    b_depth_usd = sum(float(p) * float(q) for p, q in b_bids)
    b_best_bid = float(b_bids[0][0]) if b_bids else 0

    print(f"Token: {token}")
    print(f" - MEXC Spot Asks (5 baris teratas)   : ${m_depth_usd:,.2f} | Harga: {m_best_ask}")
    print(f" - Binance Fut Bids (5 baris teratas) : ${b_depth_usd:,.2f} | Harga: {b_best_bid}")
    
    if m_depth_usd >= 500 and b_depth_usd >= 500:
        print(f" -> STATUS: SANGAT AMAN UNTUK ORDER $500 (Nol Slippage)\n")
    else:
        print(f" -> STATUS: PERLU ORDER LIMIT BERTAHAP (Kedalaman < $500)\n")

print("=" * 80 + "\n")
