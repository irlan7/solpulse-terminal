import time
import requests

INITIAL_USDT = 5000.0
INITIAL_PAXG = 2.0
INITIAL_XAUT = 0.0

MAX_EXPOSURE_OZ = 2.0
TRADE_LOT_OZ = 0.5

SPREAD_TRIGGER_EXPAND = 0.22
SPREAD_TRIGGER_CONVERGE = 0.02

FEE_LEVEL = 'BNB'
COOLDOWN_SEC = 8
POLL_INTERVAL_SEC = 2

TAKER_FEE_RATE = 0.00075 if FEE_LEVEL == 'BNB' else 0.0010
TOTAL_FEE_PCT = (TAKER_FEE_RATE * 2) * 100

wallet = {
    "USDT": INITIAL_USDT,
    "PAXG": INITIAL_PAXG,
    "XAUT": INITIAL_XAUT
}
total_trades = 0
last_status_print = 0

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

def calculate_portfolio_value(paxg_price, xaut_price):
    return wallet["USDT"] + (wallet["PAXG"] * paxg_price) + (wallet["XAUT"] * xaut_price)

def run_loop():
    global total_trades, last_status_print
    init_gold_price = 4020.0
    initial_portfolio_nav = calculate_portfolio_value(init_gold_price, init_gold_price)

    print("=== ENGINE DUAL-SIDED ARBITRAGE AKTIF ===")
    print(f"Modal Awal : ${INITIAL_USDT:.2f} USDT | {INITIAL_PAXG} oz PAXG | {INITIAL_XAUT} oz XAUT")
    print(f"Max Limit  : {MAX_EXPOSURE_OZ} oz Exposure Cap | Lot: {TRADE_LOT_OZ} oz\n")

    while True:
        try:
            now = time.time()
            paxg_depth = requests.get('https://api.binance.com/api/v3/depth?symbol=PAXGUSDT&limit=15', timeout=2).json()
            xaut_depth = requests.get('https://api.binance.com/api/v3/depth?symbol=XAUTUSDT&limit=15', timeout=2).json()

            paxg_bids = paxg_depth.get('bids', [])
            paxg_asks = paxg_depth.get('asks', [])
            xaut_bids = xaut_depth.get('bids', [])
            xaut_asks = xaut_depth.get('asks', [])

            t = time.strftime('%H:%M:%S')

            if not all([paxg_bids, paxg_asks, xaut_bids, xaut_asks]):
                time.sleep(POLL_INTERVAL_SEC)
                continue

            paxg_sell_vwap = get_vwap(paxg_bids, TRADE_LOT_OZ)
            xaut_buy_vwap = get_vwap(xaut_asks, TRADE_LOT_OZ)
            xaut_sell_vwap = get_vwap(xaut_bids, TRADE_LOT_OZ)
            paxg_buy_vwap = get_vwap(paxg_asks, TRADE_LOT_OZ)

            if not all([paxg_sell_vwap, xaut_buy_vwap, xaut_sell_vwap, paxg_buy_vwap]):
                time.sleep(POLL_INTERVAL_SEC)
                continue

            gross_expand = ((paxg_sell_vwap - xaut_buy_vwap) / xaut_buy_vwap) * 100
            net_expand = gross_expand - TOTAL_FEE_PCT

            current_nav = calculate_portfolio_value(float(paxg_bids[0][0]), float(xaut_bids[0][0]))
            pnl_nav = current_nav - initial_portfolio_nav

            # KONDISI A: EKSPANSI SPREAD
            if gross_expand >= SPREAD_TRIGGER_EXPAND and net_expand > 0:
                if wallet["PAXG"] >= TRADE_LOT_OZ and (wallet["XAUT"] + TRADE_LOT_OZ) <= MAX_EXPOSURE_OZ:
                    total_trades += 1
                    revenue_paxg = TRADE_LOT_OZ * paxg_sell_vwap * (1 - TAKER_FEE_RATE)
                    cost_xaut = TRADE_LOT_OZ * xaut_buy_vwap * (1 + TAKER_FEE_RATE)
                    net_cash_gained = revenue_paxg - cost_xaut

                    wallet["PAXG"] -= TRADE_LOT_OZ
                    wallet["XAUT"] += TRADE_LOT_OZ
                    wallet["USDT"] += net_cash_gained

                    print(f"⚡ [{t}] [FILL #{total_trades} - EKSPANSI (SELL PAXG -> BUY XAUT)]")
                    print(f"   Harga     : Jual PAXG @ ${paxg_sell_vwap:.2f} | Beli XAUT @ ${xaut_buy_vwap:.2f}")
                    print(f"   Kas Tambah: +${net_cash_gained:.2f} USDT")
                    print(f"   Dompet    : PAXG: {wallet['PAXG']:.2f} oz | XAUT: {wallet['XAUT']:.2f} oz | USDT: ${wallet['USDT']:.2f}\n")
                    time.sleep(COOLDOWN_SEC)
                    continue
                else:
                    # Cetak status standby hanya setiap 30 detik
                    if now - last_status_print > 30:
                        print(f"[{t}] ⏳ [STANDBY / CAP FULL] Menunggu konvergensi... Spread saat ini: +{gross_expand:.3f}% (Target: <={SPREAD_TRIGGER_CONVERGE}%) | Dompet: XAUT {wallet['XAUT']:.2f} oz, USDT: ${wallet['USDT']:.2f}")
                        last_status_print = now

            # KONDISI B: KONVERGENSI SPREAD
            elif gross_expand <= SPREAD_TRIGGER_CONVERGE and wallet["XAUT"] >= TRADE_LOT_OZ:
                total_trades += 1
                revenue_xaut = TRADE_LOT_OZ * xaut_sell_vwap * (1 - TAKER_FEE_RATE)
                cost_paxg = TRADE_LOT_OZ * paxg_buy_vwap * (1 + TAKER_FEE_RATE)
                net_cash_impact = revenue_xaut - cost_paxg

                wallet["XAUT"] -= TRADE_LOT_OZ
                wallet["PAXG"] += TRADE_LOT_OZ
                wallet["USDT"] += net_cash_impact

                print(f"🔄 [{t}] [FILL #{total_trades} - UNWIND (SELL XAUT -> BUY BACK PAXG)]")
                print(f"   Harga     : Jual XAUT @ ${xaut_sell_vwap:.2f} | Beli PAXG @ ${paxg_buy_vwap:.2f}")
                print(f"   Spread    : Gross {gross_expand:+.3f}%")
                print(f"   Dompet    : PAXG: {wallet['PAXG']:.2f} oz | XAUT: {wallet['XAUT']:.2f} oz | USDT: ${wallet['USDT']:.2f}\n")
                time.sleep(COOLDOWN_SEC)
                continue

        except Exception as e:
            print(f"Loop error: {e}")

        time.sleep(POLL_INTERVAL_SEC)

if __name__ == '__main__':
    run_loop()
