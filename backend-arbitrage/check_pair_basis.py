import requests

symbol = "VELODROMEUSDT"

# 1. Spot Price
spot_bbo = requests.get(f"https://api.binance.com/api/v3/ticker/bookTicker?symbol={symbol}", timeout=5).json()
spot_bid = float(spot_bbo['bidPrice'])
spot_ask = float(spot_bbo['askPrice'])

# 2. Futures Price
fapi_bbo = requests.get(f"https://fapi.binance.com/fapi/v1/ticker/bookTicker?symbol={symbol}", timeout=5).json()
fapi_bid = float(fapi_bbo['bidPrice'])
fapi_ask = float(fapi_bbo['askPrice'])

# Basis Masuk: Beli Spot di Ask, Short Futures di Bid
basis_entry = ((fapi_bid - spot_ask) / spot_ask) * 100

print("=" * 60)
print(f"AUDIT BASIS EKSEKUSI: {symbol}")
print("=" * 60)
print(f"Spot    BBO: Bid ${spot_bid:.5f} | Ask ${spot_ask:.5f}")
print(f"Futures BBO: Bid ${fapi_bid:.5f} | Ask ${fapi_ask:.5f}")
print("-" * 60)
print(f"Basis Masuk (Futures Bid vs Spot Ask): {basis_entry:+.3f}%")
if basis_entry >= 0:
    print("[+] PREMI MENGUNTUNGKAN: Harga Short Futures lebih tinggi dari Spot Beli.")
else:
    print("[-] DISKON MASUK: Ada selisih harga masuk negatif yang perlu ditutup funding.")
print("=" * 60)
