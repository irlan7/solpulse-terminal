import time
import requests

# ======================== KONFIGURASI ========================
ORDER_SIZE_OZ = 0.5       # Ukuran order pengujian (troy ounce, sesuaikan likuiditas)
FEE_LEVEL = 'BNB'         # Pilihan: 'REGULAR' (0.10% per kaki) atau 'BNB' (0.075% per kaki)
ALERT_NET_THRESHOLD = 0.05 # Minimal net profit (%) untuk membunyikan alert
POLL_INTERVAL_SEC = 3     # Interval polling dalam detik
# =============================================================

TAKER_FEE_RATE = 0.00075 if FEE_LEVEL == 'BNB' else 0.0010
TOTAL_FEE_PCT = (TAKER_FEE_RATE * 2) * 100

def compute_vwap(depth_levels, target_qty):
    accumulated_qty = 0.0
    accumulated_cost = 0.0
    for price_str, qty_str in depth_levels:
        price = float(price_str)
        qty = float(qty_str)
        fill = min(qty, target_qty - accumulated_qty)
        accumulated_cost += fill * price
        accumulated_qty += fill
        if accumulated_qty >= target_qty:
            return accumulated_cost / target_qty
    return None

def monitor():
    try:
        paxg_res = requests.get('https://api.binance.com/api/v3/depth?symbol=PAXGUSDT&limit=10', timeout=2).json()
        xaut_res = requests.get('https://api.binance.com/api/v3/depth?symbol=XAUTUSDT&limit=10', timeout=2).json()

        # VWAP Sisi Beli dan Jual
        paxg_bid = compute_vwap(paxg_res['bids'], ORDER_SIZE_OZ) # Jual PAXG
        paxg_ask = compute_vwap(paxg_res['asks'], ORDER_SIZE_OZ) # Beli PAXG
        xaut_bid = compute_vwap(xaut_res['bids'], ORDER_SIZE_OZ) # Jual XAUT
        xaut_ask = compute_vwap(xaut_res['asks'], ORDER_SIZE_OZ) # Beli XAUT

        t = time.strftime('%H:%M:%S')

        if not all([paxg_bid, paxg_ask, xaut_bid, xaut_ask]):
            print(f"[{t}] [WARNING] Kedalaman order book tidak cukup untuk ukuran {ORDER_SIZE_OZ} oz.")
            return

        # Skenario 1: Beli XAUT (murah), Jual PAXG (mahal)
        gross_1 = ((paxg_bid - xaut_ask) / xaut_ask) * 100
        net_1 = gross_1 - TOTAL_FEE_PCT
        est_usd_1 = (net_1 / 100) * (xaut_ask * ORDER_SIZE_OZ)

        # Skenario 2: Beli PAXG (murah), Jual XAUT (mahal)
        gross_2 = ((xaut_bid - paxg_ask) / paxg_ask) * 100
        net_2 = gross_2 - TOTAL_FEE_PCT
        est_usd_2 = (net_2 / 100) * (paxg_ask * ORDER_SIZE_OZ)

        # Log reguler status pasar
        print(f"[{t}] Size: {ORDER_SIZE_OZ} oz | PAXG/USDT: {paxg_bid:.2f}/{paxg_ask:.2f} | XAUT/USDT: {xaut_bid:.2f}/{xaut_ask:.2f} | Net 1 (Beli XAUT): {net_1:+.3f}% | Net 2 (Beli PAXG): {net_2:+.3f}%")

        # Notifikasi Peluang Profit
        if net_1 >= ALERT_NET_THRESHOLD:
            print(f"🚀 [PELUANG ARBITRAGE 1]")
            print(f"   Eksekusi: Beli XAUT (${xaut_ask:.2f}) -> Jual PAXG (${paxg_bid:.2f})")
            print(f"   Gross Spread : +{gross_1:.3f}% (Selisih: +${paxg_bid - xaut_ask:.2f}/oz)")
            print(f"   Net Profit   : +{net_1:.3f}% (~${est_usd_1:.2f} per {ORDER_SIZE_OZ} oz)")
            print(f"   Kapasitas Top: XAUT Ask {xaut_res['asks'][0][1]} oz | PAXG Bid {paxg_res['bids'][0][1]} oz")

        if net_2 >= ALERT_NET_THRESHOLD:
            print(f"🚀 [PELUANG ARBITRAGE 2]")
            print(f"   Eksekusi: Beli PAXG (${paxg_ask:.2f}) -> Jual XAUT (${xaut_bid:.2f})")
            print(f"   Gross Spread : +{gross_2:.3f}% (Selisih: +${xaut_bid - paxg_ask:.2f}/oz)")
            print(f"   Net Profit   : +{net_2:.3f}% (~${est_usd_2:.2f} per {ORDER_SIZE_OZ} oz)")
            print(f"   Kapasitas Top: PAXG Ask {paxg_res['asks'][0][1]} oz | XAUT Bid {xaut_res['bids'][0][1]} oz")

    except Exception as e:
        print(f"Error fetching data: {e}")

print(f"Memulai Scanner Arbitrage PAXG vs XAUT (Fee Mode: {FEE_LEVEL}, Size: {ORDER_SIZE_OZ} oz)...")
while True:
    monitor()
    time.sleep(POLL_INTERVAL_SEC)
