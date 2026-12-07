import time
import requests

# ======================== KONFIGURASI ========================
MAX_ORDER_OZ = 0.5         # Target lot per eksekusi (troy ounce)
MIN_ORDER_OZ = 0.05        # Ambang minimal lot
FEE_LEVEL = 'BNB'          # 'BNB' (0.075%) atau 'REGULAR' (0.10%)
TARGET_NET_MIN_PCT = 0.06  # Syarat profit bersih minimal (%)
COOLDOWN_SEC = 10          # Jeda waktu setelah transaksi virtual dieksekusi
POLL_INTERVAL_SEC = 2
# =============================================================

TAKER_FEE_RATE = 0.00075 if FEE_LEVEL == 'BNB' else 0.0010
TOTAL_FEE_PCT = (TAKER_FEE_RATE * 2) * 100

total_trades = 0
total_volume_usd = 0.0
cumulative_net_pnl_usd = 0.0

def get_vwap(depth_levels, target_qty):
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

def evaluate_opportunity(paxg_bids, xaut_asks):
    total_paxg_bid_qty = sum(float(b[1]) for b in paxg_bids)
    total_xaut_ask_qty = sum(float(a[1]) for a in xaut_asks)

    available_qty = min(MAX_ORDER_OZ, total_paxg_bid_qty, total_xaut_ask_qty)
    if available_qty < MIN_ORDER_OZ:
        return None

    step = 0.05
    test_qty = available_qty

    while test_qty >= MIN_ORDER_OZ:
        paxg_vwap = get_vwap(paxg_bids, test_qty)
        xaut_vwap = get_vwap(xaut_asks, test_qty)

        if paxg_vwap and xaut_vwap:
            gross = ((paxg_vwap - xaut_vwap) / xaut_vwap) * 100
            net = gross - TOTAL_FEE_PCT
            if net >= TARGET_NET_MIN_PCT:
                est_usd = (net / 100) * (xaut_vwap * test_qty)
                return {
                    "qty": round(test_qty, 4),
                    "paxg_price": paxg_vwap,
                    "xaut_price": xaut_vwap,
                    "gross_pct": gross,
                    "net_pct": net,
                    "net_usd": est_usd
                }
        test_qty -= step
    return None

def start_paper_trading():
    global total_trades, total_volume_usd, cumulative_net_pnl_usd
    print(f"=== ENGINE PAPER TRADING AKTIF (Cross-Gold Spot Arbitrage) ===")
    print(f"Target Fee Level: {FEE_LEVEL} (Roundtrip: {TOTAL_FEE_PCT:.3f}%) | Max Order: {MAX_ORDER_OZ} oz\n")

    while True:
        try:
            paxg_depth = requests.get('https://api.binance.com/api/v3/depth?symbol=PAXGUSDT&limit=15', timeout=2).json()
            xaut_depth = requests.get('https://api.binance.com/api/v3/depth?symbol=XAUTUSDT&limit=15', timeout=2).json()

            paxg_bids = paxg_depth.get('bids', [])
            xaut_asks = xaut_depth.get('asks', [])

            t = time.strftime('%H:%M:%S')

            if paxg_bids and xaut_asks:
                opp = evaluate_opportunity(paxg_bids, xaut_asks)
                if opp:
                    trade_vol = opp['qty'] * opp['xaut_price']
                    total_trades += 1
                    total_volume_usd += trade_vol
                    cumulative_net_pnl_usd += opp['net_usd']

                    print(f"⚡ [{t}] [VIRTUAL FILL #{total_trades}]")
                    print(f"   Aksi      : Jual {opp['qty']} oz PAXG @ ${opp['paxg_price']:.2f} | Beli {opp['qty']} oz XAUT @ ${opp['xaut_price']:.2f}")
                    print(f"   Spread    : Gross +{opp['gross_pct']:.3f}% | Net +{opp['net_pct']:.3f}%")
                    print(f"   Profit    : +${opp['net_usd']:.2f} (Akumulasi PnL: +${cumulative_net_pnl_usd:.2f})")
                    print(f"   Volume Tx : +${trade_vol:.2f} (Total Volume: +${total_volume_usd:.2f})")
                    print(f"   Status    : Cooldown {COOLDOWN_SEC}s sebelum re-entry...\n")
                    time.sleep(COOLDOWN_SEC)
                    continue
                else:
                    top_b = float(paxg_bids[0][0])
                    top_a = float(xaut_asks[0][0])
                    spread_bbo = (((top_b - top_a) / top_a) * 100) - TOTAL_FEE_PCT
                    print(f"[{t}] Standby... BBO Net: {spread_bbo:+.3f}% | PAXG Bid Top: {paxg_bids[0][1]} oz")
            
        except Exception as e:
            print(f"Error loop: {e}")

        time.sleep(POLL_INTERVAL_SEC)

if __name__ == '__main__':
    start_paper_trading()
