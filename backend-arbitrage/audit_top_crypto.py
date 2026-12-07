import requests

HEADERS = {"User-Agent": "Mozilla/5.0"}
CANDIDATES = ["BWETUSDT", "AINUSDT", "CATUSDT", "CAPUSDT", "JCTUSDT", "CYSUSDT", "POWERUSDT", "BANUSDT", "ZESTUSDT", "FHEUSDT"]

print("\n" + "=" * 90)
print("AUDIT KELAYAKAN CASH & CARRY BINANCE (SPOT vs FUTURES)")
print("=" * 90)
print(f"{'Pair':<12} | {'Rate 8-Jam':<11} | {'Net APY':<10} | {'Spot Ask':<12} | {'Futures Bid':<12} | {'Basis Masuk':<12} | {'Status'}")
print("-" * 90)

# Cek ketersediaan spot
spot_info = requests.get("https://api.binance.com/api/v3/exchangeInfo", headers=HEADERS, timeout=10).json()
active_spot = {s['symbol'] for s in spot_info['symbols'] if s['status'] == 'TRADING'}

# Ambil data futures
fapi_data = {x['symbol']: x for x in requests.get("https://fapi.binance.com/fapi/v1/premiumIndex", headers=HEADERS, timeout=10).json()}

for sym in CANDIDATES:
    if sym not in fapi_data:
        continue
    
    f_item = fapi_data[sym]
    rate_8h = float(f_item.get('lastFundingRate', 0)) * 100
    net_apr = (rate_8h * 3 * 365 * 0.5) * 0.7

    if sym not in active_spot:
        print(f"{sym:<12} | +{rate_8h:<9.4f}% | +{net_apr:<8.2f}% | {'TIDAK ADA':<12} | {'-':<12} | {'-':<12} | HANYA FUTURES")
        continue

    # Ambil harga real-time
    try:
        spot_depth = requests.get(f"https://api.binance.com/api/v3/ticker/bookTicker?symbol={sym}", headers=HEADERS, timeout=5).json()
        fut_depth = requests.get(f"https://fapi.binance.com/fapi/v1/ticker/bookTicker?symbol={sym}", headers=HEADERS, timeout=5).json()
        
        s_ask = float(spot_depth['askPrice'])
        f_bid = float(fut_depth['bidPrice'])
        basis = ((f_bid - s_ask) / s_ask) * 100
        
        status = "SIAP EKSEKUSI" if basis >= -0.02 else "BASIS MINUS"
        print(f"{sym:<12} | +{rate_8h:<9.4f}% | +{net_apr:<8.2f}% | {s_ask:<12.5f} | {f_bid:<12.5f} | {basis:+10.4f}% | {status}")
    except:
        pass

print("=" * 90 + "\n")
