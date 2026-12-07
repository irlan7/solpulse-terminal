import requests

HEADERS = {"User-Agent": "Mozilla/5.0"}

def scan_valid_pairs():
    print("\n" + "=" * 95)
    print("MEMINDAI SELURUH PASANGAN BINANCE YANG MEMILIKI SPOT & FUTURES AKTIF")
    print("=" * 95)

    # 1. Ambil semua koin Spot aktif (pair USDT)
    try:
        spot_res = requests.get("https://api.binance.com/api/v3/exchangeInfo", headers=HEADERS, timeout=10).json()
        active_spot = {s['symbol'] for s in spot_res['symbols'] if s['status'] == 'TRADING' and s['quoteAsset'] == 'USDT'}
    except Exception as e:
        print(f"Gagal mengambil spot data: {e}")
        return

    # 2. Ambil semua data Futures USDT-M
    try:
        fapi_res = requests.get("https://fapi.binance.com/fapi/v1/premiumIndex", headers=HEADERS, timeout=10).json()
    except Exception as e:
        print(f"Gagal mengambil futures data: {e}")
        return

    valid_candidates = []

    for item in fapi_res:
        sym = item['symbol']
        # Filter: Wajib ada di Spot Binance
        if not sym.endswith("USDT") or sym not in active_spot:
            continue

        rate = float(item.get('lastFundingRate', 0))
        mark_p = float(item.get('markPrice', 0))
        index_p = float(item.get('indexPrice', 0))

        basis = ((mark_p - index_p) / index_p) * 100 if index_p > 0 else 0

        # Ambil semua yang rate-nya positif (>= baseline 0.0100%)
        if rate >= 0.0001:
            rate_pct = rate * 100
            daily_gross = rate_pct * 3
            # Estimasi Net APY Klien (50% porsi futures, 70% share klien)
            net_apr = (daily_gross * 365 * 0.5) * 0.7
            valid_candidates.append({
                "symbol": sym,
                "rate_pct": rate_pct,
                "daily_gross": daily_gross,
                "net_apr": net_apr,
                "basis": basis
            })

    # Urutkan berdasarkan suku bunga tertinggi
    valid_candidates.sort(key=lambda x: x['rate_pct'], reverse=True)

    print(f"{'Pair':<12} | {'Rate 8-Jam':<12} | {'Gross/Hari':<12} | {'Net APY':<12} | {'Basis (Futures vs Spot)':<24} | {'Status'}")
    print("-" * 95)

    for c in valid_candidates[:15]:
        status = "SIAP MASUK" if c['basis'] >= -0.02 else "BASIS MINUS"
        print(f"{c['symbol']:<12} | +{c['rate_pct']:<10.4f}% | +{c['daily_gross']:<10.4f}% | +{c['net_apr']:<10.2f}% | {c['basis']:+10.4f}%                | {status}")

    print("=" * 95 + "\n")

if __name__ == "__main__":
    scan_valid_pairs()
