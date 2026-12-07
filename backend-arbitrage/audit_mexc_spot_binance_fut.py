import requests

HEADERS = {"User-Agent": "Mozilla/5.0"}
TARGETS = ["AIN", "CAT", "CAP", "BAN", "BWET", "JCT", "CYS", "POWER", "TWST"]

print("\n" + "=" * 95)
print("AUDIT JALUR LINTAS BURSA: BELI SPOT MEXC -> SHORT FUTURES BINANCE")
print("=" * 95)
print(f"{'Token':<8} | {'Futures Binance':<16} | {'Net APY':<10} | {'Spot MEXC Ask':<14} | {'Fut Binance Bid':<16} | {'Basis Masuk':<12} | {'Status Eksekusi'}")
print("-" * 95)

# 1. Ambil data funding rate & book ticker Binance Futures
try:
    b_rates = {x['symbol']: x for x in requests.get("https://fapi.binance.com/fapi/v1/premiumIndex", headers=HEADERS, timeout=10).json()}
    b_tickers = {x['symbol']: x for x in requests.get("https://fapi.binance.com/fapi/v1/ticker/bookTicker", headers=HEADERS, timeout=10).json()}
except Exception as e:
    print(f"Gagal mengambil data Binance Futures: {e}")
    exit()

# 2. Ambil seluruh data Spot MEXC
try:
    mexc_spots = {x['symbol']: x for x in requests.get("https://api.mexc.com/api/v3/ticker/bookTicker", headers=HEADERS, timeout=10).json()}
except Exception as e:
    print(f"Gagal mengambil data MEXC Spot: {e}")
    exit()

for token in TARGETS:
    pair_usdt = f"{token}USDT"
    
    if pair_usdt not in b_rates or pair_usdt not in b_tickers:
        continue
        
    rate_8h = float(b_rates[pair_usdt].get('lastFundingRate', 0)) * 100
    net_apr = (rate_8h * 3 * 365 * 0.5) * 0.7
    b_fut_bid = float(b_tickers[pair_usdt].get('bidPrice', 0))
    
    # Cek ketersediaan di Spot MEXC
    if pair_usdt not in mexc_spots:
        print(f"{token:<8} | +{rate_8h:<14.4f}% | +{net_apr:<8.2f}% | {'TIDAK TERSEDIA':<14} | {b_fut_bid:<16.5f} | {'-':<12} | SPOT TIDAK ADA DI MEXC")
        continue
        
    m_spot_ask = float(mexc_spots[pair_usdt].get('askPrice', 0))
    
    if m_spot_ask <= 0 or b_fut_bid <= 0:
        continue
        
    basis = ((b_fut_bid - m_spot_ask) / m_spot_ask) * 100
    
    status = "SIAP EKSEKUSI" if basis >= -0.05 else "BASIS MINUS"
    print(f"{token:<8} | +{rate_8h:<14.4f}% | +{net_apr:<8.2f}% | {m_spot_ask:<14.5f} | {b_fut_bid:<16.5f} | {basis:+10.4f}% | {status}")

print("=" * 95 + "\n")
