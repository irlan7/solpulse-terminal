import time
import requests

# ======================== KONFIGURASI ========================
MAX_ORDER_OZ = 0.5         # Batas maksimal ukuran order (troy ounce)
MIN_ORDER_OZ = 0.05        # Batas minimal ukuran order agar layak fee (~$200)
FEE_LEVEL = 'BNB'          # 'BNB' (0.075%) atau 'REGULAR' (0.10%)
TARGET_NET_MIN_PCT = 0.06  # Margin bersih minimal yang wajib dicapai (%)
POLL_INTERVAL_SEC = 3
# =============================================================

TAKER_FEE_RATE = 0.00075 if FEE_LEVEL == 'BNB' else 0.0010
TOTAL_FEE_PCT = (TAKER_FEE_RATE * 2) * 100

def get_vwap_for_qty(depth_levels, target_qty):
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

def analyze_paxg_first_depth(paxg_bids, xaut_asks):
    """
    Menemukan ukuran eksekusi maksimal yang tersedia pada order book PAXG Bid
    yang tetap menghasilkan Net Profit di atas ambang batas TARGET_NET_MIN_PCT.
    """
    total_paxg_bid_qty = sum(float(b[1]) for b in paxg_bids)
    total_xaut_ask_qty = sum(float(a[1]) for a in xaut_asks)

    # Batasi kapasitas maksimal berdasarkan likuiditas gabungan dan konfigurasi
    available_qty = min(MAX_ORDER_OZ, total_paxg_bid_qty, total_xaut_ask_qty)
    
    if available_qty < MIN_ORDER_OZ:
        return None

    # Pengujian bertahap dari kapasitas maksimal turun ke minimal
    step = 0.05
    test_qty = available_qty
    best_viable_candidate = None

    while test_qty >= MIN_ORDER_OZ:
        paxg_vwap_sell = get_vwap_for_qty(paxg_bids, test_qty)
        xaut_vwap_buy = get_vwap_for_qty(xaut_asks, test_qty)

        if paxg_vwap_sell and xaut_vwap_buy:
            gross_spread = ((paxg_vwap_sell - xaut_vwap_buy) / xaut_vwap_buy) * 100
            net_spread = gross_spread - TOTAL_FEE_PCT
            
            if net_spread >= TARGET_NET_MIN_PCT:
                est_usd = (net_spread / 100) * (xaut_vwap_buy * test_qty)
                best_viable_candidate = {
                    "qty": round(test_qty, 4),
                    "paxg_vwap": paxg_vwap_sell,
                    "xaut_vwap": xaut_vwap_buy,
                    "gross_spread": gross_spread,
                    "net_spread": net_spread,
                    "est_usd": est_usd,
                    "top_paxg_bid_qty": float(paxg_bids[0][1]),
                    "top_xaut_ask_qty": float(xaut_asks[0][1])
                }
                break  # Ambil ukuran volume optimal terbesar yang memenuhi kriteria profit
        test_qty -= step

    return best_viable_candidate

def monitor():
    try:
        paxg_res = requests.get('https://api.binance.com/api/v3/depth?symbol=PAXGUSDT&limit=15', timeout=2).json()
        xaut_res = requests.get('https://api.binance.com/api/v3/depth?symbol=XAUTUSDT&limit=15', timeout=2).json()

        paxg_bids = paxg_res.get('bids', [])
        xaut_asks = xaut_res.get('asks', [])

        t = time.strftime('%H:%M:%S')

        if not paxg_bids or not xaut_asks:
            print(f"[{t}] [ERROR] Gagal memuat data order book.")
            return

        top_paxg_bid = float(paxg_bids[0][0])
        top_paxg_qty = float(paxg_bids[0][1])
        top_xaut_ask = float(xaut_asks[0][0])
        top_xaut_qty = float(xaut_asks[0][1])

        raw_bbo_net = (((top_paxg_bid - top_xaut_ask) / top_xaut_ask) * 100) - TOTAL_FEE_PCT

        # Analisis kedalaman bertingkat (PAXG-First)
        decision = analyze_paxg_first_depth(paxg_bids, xaut_asks)

        print(f"[{t}] BBO Net: {raw_bbo_net:+.3f}% | PAXG Bid Top: {top_paxg_qty:.4f} oz | XAUT Ask Top: {top_xaut_qty:.4f} oz")

        if decision:
            print(f"🎯 [EKSEKUSI ADAPTIF VALID]")
            print(f"   Ukuran Aman : {decision['qty']} oz (~${decision['qty'] * decision['xaut_vwap']:.2f} volume)")
            print(f"   VWAP Jual   : PAXG ${decision['paxg_vwap']:.2f} (Top Bid: {decision['top_paxg_bid_qty']:.4f} oz)")
            print(f"   VWAP Beli   : XAUT ${decision['xaut_vwap']:.2f} (Top Ask: {decision['top_xaut_ask_qty']:.4f} oz)")
            print(f"   Spread Net  : +{decision['net_spread']:.3f}% (Gross: +{decision['gross_spread']:.3f}%)")
            print(f"   Est. Profit : +${decision['est_usd']:.2f} bersih")
            print("-" * 65)
        else:
            if top_paxg_qty < MIN_ORDER_OZ:
                print(f"   ↳ [LEKAS MELEMAH] Likuiditas PAXG terlalu tipis (< {MIN_ORDER_OZ} oz). Menunggu depth terisi.")

    except Exception as e:
        print(f"Fetch error: {e}")

print(f"Memulai PAXG-First Adaptive Depth Scanner...")
while True:
    monitor()
    time.sleep(POLL_INTERVAL_SEC)
