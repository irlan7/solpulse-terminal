import requests

PAIRS_BINANCE = [
    "LUNCUSDT", "PEPEUSDT", "SHIBUSDT", "BONKUSDT", "FLOKIUSDT",
    "DOGEUSDT", "NEARUSDT", "GALAUSDT", "JASMYUSDT", "SUIUSDT",
    "SEIUSDT", "FETUSDT"
]

# Pemetaan format simbol OKX (misal: LUNCUSDT -> LUNC-USDT)
MAP_OKX = {sym: f"{sym[:-4]}-USDT" for sym in PAIRS_BINANCE}

print("Mengambil order book dari Binance & OKX Spot...")

# 1. Binance bookTicker
try:
    r_bin = requests.get("https://api.binance.com/api/v3/ticker/bookTicker", timeout=10).json()
    bin_books = {x['symbol']: x for x in r_bin if x['symbol'] in PAIRS_BINANCE}
except Exception as e:
    print(f"Error Binance: {e}")
    bin_books = {}

# 2. OKX Tickers
try:
    r_okx = requests.get("https://www.okx.com/api/v5/market/tickers?instType=SPOT", timeout=10).json()
    okx_list = r_okx.get('data', [])
    okx_books = {item['instId']: item for item in okx_list}
except Exception as e:
    print(f"Error OKX: {e}")
    okx_books = {}

# Total Taker Fee: Binance (0.10%) + OKX (0.10%) = 0.20%
TOTAL_FEE = 0.0020

results = []

for sym_bin, sym_okx in MAP_OKX.items():
    if sym_bin in bin_books and sym_okx in okx_books:
        b_item = bin_books[sym_bin]
        o_item = okx_books[sym_okx]
        
        b_ask = float(b_item['askPrice'])
        b_bid = float(b_item['bidPrice'])
        
        o_ask = float(o_item['askPx']) if o_item.get('askPx') else 0.0
        o_bid = float(o_item['bidPx']) if o_item.get('bidPx') else 0.0
        
        # Arah 1: Beli Binance -> Jual OKX
        if b_ask > 0 and o_bid > 0:
            gross_1 = (o_bid - b_ask) / b_ask
            net_1 = gross_1 - TOTAL_FEE
            results.append((sym_bin, "Binance -> OKX", b_ask, o_bid, net_1))
            
        # Arah 2: Beli OKX -> Jual Binance
        if o_ask > 0 and b_bid > 0:
            gross_2 = (b_bid - o_ask) / o_ask
            net_2 = gross_2 - TOTAL_FEE
            results.append((sym_bin, "OKX -> Binance", o_ask, b_bid, net_2))

results.sort(key=lambda x: x[4], reverse=True)

print("\n" + "=" * 80)
print(f"{'SYMBOL':<10} | {'ARAH':<18} | {'HARGA BELI':<14} | {'HARGA JUAL':<14} | {'NET SPREAD':<10}")
print("=" * 80)

if not results:
    print("Tidak ada pasangan koin yang cocok atau pasar tidak aktif.")
else:
    for sym, direction, buy_p, sell_p, net_spread in results:
        flag = "🔥" if net_spread >= 0.003 else ("✅" if net_spread > 0 else "  ")
        print(f"{sym:<10} | {direction:<18} | {buy_p:<14.8f} | {sell_p:<14.8f} | {flag} {net_spread*100:+.3f}%")
