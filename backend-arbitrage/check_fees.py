import requests

# Mengambil status promosi fee publik untuk pasangan FDUSDUSDT & USDCUSDT
url = "https://api.binance.com/api/v3/exchangeInfo?symbols=[\"FDUSDUSDT\",\"USDCUSDT\"]"
res = requests.get(url).json()

for s in res.get("symbols", []):
    sym = s["symbol"]
    print(f"=== {sym} ===")
    print(f"Base Asset : {s['baseAsset']} | Quote Asset: {s['quoteAsset']}")
    print(f"Status     : {s['status']}")
    
    # Cek filter tick dan lot size
    for f in s["filters"]:
        if f["filterType"] == "PRICE_FILTER":
            print(f"Tick Size  : {f['tickSize']}")
        elif f["filterType"] == "LOT_SIZE":
            print(f"Min Qty    : {f['minQty']} | Step Size: {f['stepSize']}")
        elif f["filterType"] == "NOTIONAL":
            print(f"Min Notional: ${float(f.get('minNotional', 0)):.2f}")
    print()
