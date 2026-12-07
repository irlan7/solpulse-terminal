import requests
import json

def get_safe_funding_pairs():
    print("[-] Menghubungi API Binance (Spot & Futures)...")
    
    # 1. Ambil info instrumen Spot untuk memfilter status TRADING & Tags
    spot_info = requests.get("https://api.binance.com/api/v3/exchangeInfo", timeout=10).json()
    spot_symbols = {}
    for s in spot_info['symbols']:
        if s['quoteAsset'] == 'USDT' and s['status'] == 'TRADING':
            # Deteksi tag berisiko di metadata Spot jika ada
            tags = s.get('tags', [])
            spot_symbols[s['symbol']] = {
                'baseAsset': s['baseAsset'],
                'tags': tags,
                'is_spot_trading': True
            }

    # 2. Ambil semua premiumIndex & funding rate Futures terkini
    f_prem = requests.get("https://fapi.binance.com/fapi/v1/premiumIndex", timeout=10).json()

    candidates = []
    
    # Daftar blacklist manual untuk token yang sedang rebrand / delisting / corporate action
    BLACKLIST = ["VELODROMEUSDT", "LUNAUSDT", "USTCUSDT"]

    for f in f_prem:
        symbol = f['symbol']
        if not symbol.endswith("USDT") or symbol in BLACKLIST:
            continue
            
        # Syarat Mutlak Cash & Carry: Koin wajib aktif diperdagangkan di SPOT
        if symbol not in spot_symbols:
            continue
            
        rate = float(f['lastFundingRate'])
        mark_price = float(f['markPrice'])
        index_price = float(f['indexPrice']) if float(f['indexPrice']) > 0 else mark_price
        
        # Hitung Basis (Spread Futures vs Spot Index)
        basis_pct = ((mark_price - index_price) / index_price) * 100
        apr = rate * 3 * 365 * 100 # Konversi ke Gross APR Tahunan
        
        # Saring hanya yang memiliki funding rate positif dan sehat (>= +0.0100%)
        if rate >= 0.0001:
            candidates.append({
                'symbol': symbol,
                'rate_8h_pct': rate * 100,
                'apr_pct': apr,
                'basis_pct': basis_pct,
                'mark_price': mark_price,
                'tags': spot_symbols[symbol]['tags']
            })

    # Urutkan berdasarkan funding rate tertinggi
    candidates.sort(key=lambda x: x['rate_8h_pct'], reverse=True)
    return candidates

if __name__ == "__main__":
    results = get_safe_funding_pairs()
    print("\n" + "=" * 80)
    print(f"{'SYMBOL':<16} | {'RATE (8 Jam)':<14} | {'GROSS APR':<12} | {'BASIS %':<10} | {'CATATAN'}")
    print("=" * 80)
    
    # Tampilkan top 15 koin terbaik
    for c in results[:15]:
        tag_str = ", ".join(c['tags']) if c['tags'] else "Clean / Mainstream"
        print(f"{c['symbol']:<16} | {c['rate_8h_pct']:>+10.4f}%   | {c['apr_pct']:>+9.2f}%  | {c['basis_pct']:>+7.4f}%  | {tag_str}")
    print("=" * 80)
