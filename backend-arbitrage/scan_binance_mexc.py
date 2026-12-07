import requests

# Daftar pasangan koin potensial (memecoin, altcoin volatil, & sub-penny)
PAIRS = [
    "LUNCUSDT",
    "PEPEUSDT",
    "SHIBUSDT",
    "BONKUSDT",
    "FLOKIUSDT",
    "DOGEUSDT",
    "NEARUSDT",
    "GALAUSDT",
    "JASMYUSDT",
    "SUIUSDT",
    "SEIUSDT",
    "FETUSDT"
]

print("Mengambil data order book dari Binance & MEXC...")

# 1. Binance bookTicker
try:
    r_bin = requests.get("https://api.binance.com/api/v3/ticker/bookTicker", timeout=10).json()
    bin_books = {x['symbol']: x for x in r_bin if x['symbol'] in PAIRS}
except Exception as e:
    print(f"Error Binance: {e}")
    bin_books = {}

# 2. MEXC bookTicker
try:
    r_mexc = requests.get("https://api.mexc.com/api/v3/ticker/bookTicker", timeout=10).json()
    mexc_books = {x['symbol']: x for x in r_mexc if x['symbol'] in PAIRS}
except Exception as e:
    print(f"Error MEXC: {e}")
    mexc_books = {}

# Total Taker Fee: Binance (0.10%) + MEXC (0.05%) = 0.15%
TOTAL_FEE = 0.0015

results = []

for sym in PAIRS:
    if sym in bin_books and sym in mexc_books:
        b_ask = float(bin_books[sym]['askPrice'])
        b_bid = float(bin_books[sym]['bidPrice'])
        
        m_ask = float(mexc_books[sym]['askPrice'])
        m_bid = float(mexc_books[sym]['bidPrice'])
        
        # Arah 1: Beli Binance -> Jual MEXC
        if b_ask > 0 and m_bid > 0:
            gross_1 = (m_bid - b_ask) / b_ask
            net_1 = gross_1 - TOTAL_FEE
            results.append((sym, "Binance -> MEXC", b_ask, m_bid, net_1))
            
        # Arah 2: Beli MEXC -> Jual Binance
        if m_ask > 0 and b_bid > 0:
            gross_2 = (b_bid - m_ask) / m_ask
            net_2 = gross_2 - TOTAL_FEE
            results.append((sym, "MEXC -> Binance", m_ask, b_bid, net_2))

results.sort(key=lambda x: x[4], reverse=True)

print("\n" + "=" * 80)
print(f"{'SYMBOL':<10} | {'ARAH':<18} | {'HARGA BELI':<14} | {'HARGA JUAL':<14} | {'NET SPREAD':<10}")
print("=" * 80)

for sym, direction, buy_p, sell_p, net_spread in results:
    flag = "🔥" if net_spread >= 0.003 else ("✅" if net_spread > 0 else "  ")
    print(f"{sym:<10} | {direction:<18} | {buy_p:<14.8f} | {sell_p:<14.8f} | {flag} {net_spread*100:+.3f}%")
