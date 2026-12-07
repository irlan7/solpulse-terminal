import time
import requests

# Konfigurasi simulasi
ORDER_SIZE_OZ = 1.0       # Ukuran order pengujian (1 troy ounce ≈ $4.014)
TAKER_FEE_PCT = 0.15      # Total estimasi fee taker bolak-balik (0.15% = 0.075% spot + 0.075% perp)

def get_depth_vwap(bids_or_asks, target_qty):
    accumulated_qty = 0.0
    accumulated_cost = 0.0
    for price_str, qty_str in bids_or_asks:
        price = float(price_str)
        qty = float(qty_str)
        fill_qty = min(qty, target_qty - accumulated_qty)
        accumulated_cost += fill_qty * price
        accumulated_qty += fill_qty
        if accumulated_qty >= target_qty:
            return accumulated_cost / target_qty
    return None

def run_scanner():
    try:
        s_depth = requests.get('https://api.binance.com/api/v3/depth?symbol=XAUTUSDT&limit=10', timeout=2).json()
        f_depth = requests.get('https://fapi.binance.com/fapi/v1/depth?symbol=XAUTUSDT&limit=10', timeout=2).json()
        fxau_depth = requests.get('https://fapi.binance.com/fapi/v1/depth?symbol=XAUUSDT&limit=10', timeout=2).json()

        spot_ask = get_depth_vwap(s_depth['asks'], ORDER_SIZE_OZ) # Beli Spot
        spot_bid = get_depth_vwap(s_depth['bids'], ORDER_SIZE_OZ) # Jual Spot
        
        fxaut_bid = get_depth_vwap(f_depth['bids'], ORDER_SIZE_OZ) # Short Perp XAUT
        fxaut_ask = get_depth_vwap(f_depth['asks'], ORDER_SIZE_OZ) # Long Perp XAUT
        
        fxau_bid = get_depth_vwap(fxau_depth['bids'], ORDER_SIZE_OZ) # Short Perp XAU

        t = time.strftime('%H:%M:%S')

        if not all([spot_ask, spot_bid, fxaut_bid, fxaut_ask, fxau_bid]):
            print(f"[{t}] [WARNING] Likuiditas tidak cukup untuk {ORDER_SIZE_OZ} oz!")
            return

        # Skenario 1: Cash & Carry (Beli Spot + Short Perp XAUT)
        gross_cc = ((fxaut_bid - spot_ask) / spot_ask) * 100
        net_cc = gross_cc - TAKER_FEE_PCT

        # Skenario 2: Reverse Carry (Short Spot + Long Perp XAUT)
        gross_rev = ((spot_bid - fxaut_ask) / fxaut_ask) * 100
        net_rev = gross_rev - TAKER_FEE_PCT

        # Skenario 3: Cross TradFi (Beli Spot XAUT + Short Perp XAU)
        gross_tradfi = ((fxau_bid - spot_ask) / spot_ask) * 100
        net_tradfi = gross_tradfi - TAKER_FEE_PCT

        # Tampilkan status reguler
        print(f"[{t}] CC_Net: {net_cc:+.3f}% | Rev_Net: {net_rev:+.3f}% | TradFi_Gross: {gross_tradfi:+.3f}% | TopBidQty: {f_depth['bids'][0][1]}")

        # Alert hanya jika profit bersih riil > 0
        if net_cc > 0:
            est_usd = (net_cc / 100) * (spot_ask * ORDER_SIZE_OZ)
            print(f"🚀 [SIGNAL ARB CC] Net: +{net_cc:.3f}% (~${est_usd:.2f}) | BuySpot: {spot_ask:.2f} ShortPerp: {fxaut_bid:.2f}")

        if net_rev > 0:
            est_usd = (net_rev / 100) * (fxaut_ask * ORDER_SIZE_OZ)
            print(f"🚀 [SIGNAL ARB REV] Net: +{net_rev:.3f}% (~${est_usd:.2f}) | SellSpot: {spot_bid:.2f} LongPerp: {fxaut_ask:.2f}")

        if gross_tradfi > 0.35:
            print(f"⚠️ [TRADFI SPIKE] Gross: +{gross_tradfi:.3f}% | Diskon XAUT vs Emas Dunia Melebar")

    except Exception as e:
        print(f"Fetch error: {e}")

print(f"Scanner aktif (Fee threshold: {TAKER_FEE_PCT}%)...")
while True:
    run_scanner()
    time.sleep(3)
