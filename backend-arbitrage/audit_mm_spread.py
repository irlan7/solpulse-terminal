import requests
import time

def check_bbo():
    # 1. Binance PAXG & XAUT
    b_paxg = requests.get("https://api.binance.com/api/v3/ticker/bookTicker?symbol=PAXGUSDT", timeout=5).json()
    b_xaut = requests.get("https://api.binance.com/api/v3/ticker/bookTicker?symbol=XAUTUSDT", timeout=5).json()
    
    # 2. Bybit XAUT
    byb_xaut = requests.get("https://api.bybit.com/v5/market/tickers?category=spot&symbol=XAUTUSDT", timeout=5).json()
    byb_item = byb_xaut.get("result", {}).get("list", [{}])[0]
    
    # Hitung Bid-Ask Spread internal: ((Ask - Bid) / Bid) * 100
    bp_bid, bp_ask = float(b_paxg['bidPrice']), float(b_paxg['askPrice'])
    bx_bid, bx_ask = float(b_xaut['bidPrice']), float(b_xaut['askPrice'])
    by_bid, by_ask = float(byb_item['bid1Price']), float(byb_item['ask1Price'])
    
    s_b_paxg = ((bp_ask - bp_bid) / bp_bid) * 100
    s_b_xaut = ((bx_ask - bx_bid) / bx_bid) * 100
    s_by_xaut = ((by_ask - by_bid) / by_bid) * 100
    
    return (s_b_paxg, bp_bid, bp_ask), (s_b_xaut, bx_bid, bx_ask), (s_by_xaut, by_bid, by_ask)

print(f"{'Waktu':<10} | {'Binance PAXG Spread':<20} | {'Binance XAUT Spread':<20} | {'Bybit XAUT Spread':<20}")
print("-" * 75)

for _ in range(10):
    t = time.strftime('%H:%M:%S')
    paxg, xaut_bin, xaut_byb = check_bbo()
    print(f"{t:<10} | {paxg[0]:.4f}% (${paxg[2]-paxg[1]:.2f}){'':<5} | {xaut_bin[0]:.4f}% (${xaut_bin[2]-xaut_bin[1]:.2f}){'':<5} | {xaut_byb[0]:.4f}% (${xaut_byb[2]-xaut_byb[1]:.2f})")
    time.sleep(3)
