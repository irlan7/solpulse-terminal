import requests
import time

# Daftar pasangan koin potensial dengan volatilitas dan tick-gap tinggi
PAIRS = [
    "LUNCUSDT",
    "PEPEUSDT",
    "SHIBUSDT",
    "FLOKIUSDT",
    "BONKUSDT",
    "DOGEUSDT",
    "NEARUSDT",
    "FTMUSDT",
    "GALAUSDT",
    "JASMYUSDT"
]

print(f"{'SYMBOL':<10} | {'DIR':<17} | {'BUY (Binance)':<14} | {'SELL (Bybit)':<14} | {'NET SPREAD':<10}")
print("-" * 75)

# Ambil order book Binance (bids/asks terbaik)
try:
    bin_res = requests.get("https://api.binance.com/api/v3/ticker/bookTicker").json()
    bin_books = {item['symbol']: item for item in bin_res if item['symbol'] in PAIRS}
except Exception as e:
    print(f"Gagal mengambil data Binance: {e}")
    bin_books = {}

# Ambil order book Bybit (bids/asks terbaik)
try:
    byb_res = requests.get("https://api.bybit.com/v5/market/tickers?category=spot").json()
    byb_list = byb_res.get('result', {}).get('list', [])
    byb_books = {item['symbol']: item for item in byb_list if item['symbol'] in PAIRS}
except Exception as e:
    print(f"Gagal mengambil data Bybit: {e}")
    byb_books = {}

TAKER_FEE_TOTAL = 0.0020  # 0.1% Binance + 0.1% Bybit

results = []

for sym in PAIRS:
    if sym in bin_books and sym in byb_books:
        b_ask = float(bin_books[sym]['askPrice'])  # Harga beli di Binance
        b_bid = float(bin_books[sym]['bidPrice'])  # Harga jual di Binance
        
        y_ask = float(byb_books[sym]['ask1Price']) # Harga beli di Bybit
        y_bid = float(byb_books[sym]['bid1Price']) # Harga jual di Bybit
        
        # Rute A: Beli Binance -> Jual Bybit
        if b_ask > 0 and y_bid > 0:
            gross_a = (y_bid - b_ask) / b_ask
            net_a = gross_a - TAKER_FEE_TOTAL
            results.append((sym, "Binance -> Bybit", b_ask, y_bid, net_a))
            
        # Rute B: Beli Bybit -> Jual Binance
        if y_ask > 0 and b_bid > 0:
            gross_b = (b_bid - y_ask) / y_ask
            net_b = gross_b - TAKER_FEE_TOTAL
            results.append((sym, "Bybit -> Binance", y_ask, b_bid, net_b))

# Urutkan berdasarkan Net Spread tertinggi
results.sort(key=lambda x: x[4], reverse=True)

for sym, direction, buy_p, sell_p, net_spread in results:
    color_flag = "🔥" if net_spread > 0.003 else ("✅" if net_spread > 0 else "  ")
    print(f"{sym:<10} | {direction:<17} | {buy_p:<14.8f} | {sell_p:<14.8f} | {color_flag} {net_spread*100:+.3f}%")
