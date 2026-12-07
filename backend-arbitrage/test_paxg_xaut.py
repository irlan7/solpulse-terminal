import requests

try:
    paxg = requests.get('https://api.binance.com/api/v3/ticker/bookTicker?symbol=PAXGUSDT', timeout=3).json()
    xaut = requests.get('https://api.binance.com/api/v3/ticker/bookTicker?symbol=XAUTUSDT', timeout=3).json()

    paxg_bid = float(paxg['bidPrice'])
    paxg_ask = float(paxg['askPrice'])
    xaut_bid = float(xaut['bidPrice'])
    xaut_ask = float(xaut['askPrice'])

    # Skenario 1: Beli XAUT (murah), Jual PAXG (mahal)
    arb_sell_paxg_pct = ((paxg_bid - xaut_ask) / xaut_ask) * 100

    # Skenario 2: Beli PAXG (murah), Jual XAUT (mahal)
    arb_sell_xaut_pct = ((xaut_bid - paxg_ask) / paxg_ask) * 100

    print(f"PAXG BBO : Bid ${paxg_bid:.2f} | Ask ${paxg_ask:.2f} (Qty: {paxg['bidQty']} / {paxg['askQty']})")
    print(f"XAUT BBO : Bid ${xaut_bid:.2f} | Ask ${xaut_ask:.2f} (Qty: {xaut['bidQty']} / {xaut['askQty']})")
    print("-" * 50)
    print(f"Beli XAUT -> Jual PAXG Spread Kotor: {arb_sell_paxg_pct:+.3f}%")
    print(f"Beli PAXG -> Jual XAUT Spread Kotor: {arb_sell_xaut_pct:+.3f}%")

except Exception as e:
    print(f"Error: {e}")
