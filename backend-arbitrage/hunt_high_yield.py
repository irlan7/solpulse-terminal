import requests

def hunt_opportunities():
    print("\n" + "=" * 80)
    print("MEMINDAI PELUANG ARBITRASE HIGH-YIELD (SETTLEMENT 3X SEHARI)")
    print("=" * 80)
    
    try:
        spot_res = requests.get("https://api.binance.com/api/v3/exchangeInfo", timeout=10).json()
        active_spot = {s['symbol'] for s in spot_res['symbols'] if s['status'] == 'TRADING' and s['quoteAsset'] == 'USDT'}
    except Exception as e:
        print(f"Gagal mengambil data spot: {e}")
        return

    try:
        fapi_res = requests.get("https://fapi.binance.com/fapi/v1/premiumIndex", timeout=10).json()
    except Exception as e:
        print(f"Gagal mengambil data futures: {e}")
        return

    opportunities = []

    for item in fapi_res:
        symbol = item['symbol']
        if not symbol.endswith("USDT") or symbol not in active_spot:
            continue
            
        funding_rate = float(item.get('lastFundingRate', 0))
        mark_price = float(item.get('markPrice', 0))
        index_price = float(item.get('indexPrice', 0))
        
        basis = ((mark_price - index_price) / index_price) * 100 if index_price > 0 else 0
        
        # Ambang batas diturunkan ke +0.0150% (di atas baseline standar +0.0100%)
        if funding_rate > 0.0001:
            rate_8h = funding_rate * 100
            daily_gross = rate_8h * 3
            net_apr = (daily_gross * 365 * 0.5) * 0.7
            
            opportunities.append({
                "symbol": symbol,
                "rate_8h": rate_8h,
                "daily_gross": daily_gross,
                "net_apr": net_apr,
                "basis": basis
            })

    opportunities.sort(key=lambda x: x['rate_8h'], reverse=True)

    if not opportunities:
        print("Semua aset berada di baseline standar (+0.0100%) atau di bawahnya.")
    else:
        print(f"{'Simbol':<12} | {'Rate 8-Jam':<11} | {'Gross Harian':<14} | {'Net APY Klien':<14} | {'Basis Masuk'}")
        print("-" * 80)
        for op in opportunities[:10]:
            print(f"{op['symbol']:<12} | +{op['rate_8h']:<9.4f}% | +{op['daily_gross']:<12.4f}% | +{op['net_apr']:<12.2f}% | {op['basis']:+.4f}%")
            
    print("=" * 80 + "\n")

if __name__ == "__main__":
    hunt_opportunities()
