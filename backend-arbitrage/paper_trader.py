import asyncio
import aiohttp
import time
from decimal import Decimal

# Konfigurasi Saldo Dummy Pre-Funded
INITIAL_USDT = Decimal("500.0")
balances = {
    "BINANCE": {"USDT": Decimal("250.0"), "LUNC": Decimal("0.0")},
    "BYBIT":   {"USDT": Decimal("0.0"),   "LUNC": Decimal("5650000.0")} # Nilai ~250 USDT
}

TRADE_SIZE_USD = Decimal("50.0")      # Ukuran per eksekusi
TAKER_FEE_PCT = Decimal("0.001")      # 0.1% per leg
MIN_NET_SPREAD = Decimal("0.002")     # Eksekusi hanya jika Net >= 0.2%
COOLDOWN_SEC = 5.0                    # Jeda antar order untuk mencegah spam
last_trade_time = 0.0

total_profit_usdt = Decimal("0.0")
successful_trades = 0

async def fetch_pair_data(session):
    url_bin = "https://api.binance.com/api/v3/ticker/bookTicker?symbol=LUNCUSDT"
    url_byb = "https://api.bybit.com/v5/market/tickers?category=spot&symbol=LUNCUSDT"
    try:
        async with session.get(url_bin) as r1, session.get(url_byb) as r2:
            d1 = await r1.json()
            d2 = await r2.json()
            
            byb_item = d2.get("result", {}).get("list", [])[0]
            return {
                "bin_ask": Decimal(d1["askPrice"]),
                "bin_ask_qty": Decimal(d1["askQty"]),
                "byb_bid": Decimal(byb_item["bid1Price"]),
                "byb_bid_qty": Decimal(byb_item["bid1Size"])
            }
    except Exception:
        return None

def simulate_execution(data):
    global last_trade_time, total_profit_usdt, successful_trades
    now = time.time()
    if (now - last_trade_time) < COOLDOWN_SEC:
        return

    buy_price = data["bin_ask"]
    sell_price = data["byb_bid"]
    
    # Kapasitas likuiditas di best price
    buy_cap = buy_price * data["bin_ask_qty"]
    sell_cap = sell_price * data["byb_bid_qty"]
    
    if buy_cap < TRADE_SIZE_USD or sell_cap < TRADE_SIZE_USD:
        return

    gross_pct = (sell_price - buy_price) / buy_price
    net_pct = gross_pct - (TAKER_FEE_PCT * 2)

    if net_pct < MIN_NET_SPREAD:
        return

    # Validasi Saldo Pre-Funded
    qty_to_trade = (TRADE_SIZE_USD / buy_price).quantize(Decimal("1"))
    cost_usdt = (qty_to_trade * buy_price) * (Decimal("1") + TAKER_FEE_PCT)
    revenue_usdt = (qty_to_trade * sell_price) * (Decimal("1") - TAKER_FEE_PCT)

    if balances["BINANCE"]["USDT"] < cost_usdt:
        print("⚠️ [INSUFFICIENT BALANCE] Binance USDT habis.")
        return
    if balances["BYBIT"]["LUNC"] < qty_to_trade:
        print("⚠️ [INSUFFICIENT BALANCE] Bybit LUNC habis. Butuh rebalancing.")
        return

    # Eksekusi Dua Kaki (Simulasi Fill Instan)
    balances["BINANCE"]["USDT"] -= cost_usdt
    balances["BINANCE"]["LUNC"] += qty_to_trade
    
    balances["BYBIT"]["LUNC"] -= qty_to_trade
    balances["BYBIT"]["USDT"] += revenue_usdt

    net_pnl = revenue_usdt - cost_usdt
    total_profit_usdt += net_pnl
    successful_trades += 1
    last_trade_time = now

    print(f"\n✅ [PAPER FILL #{successful_trades}]")
    print(f"   Kaki 1: BELI  {qty_to_trade} LUNC @ Binance ({buy_price}) | Cost: ${cost_usdt:.3f}")
    print(f"   Kaki 2: JUAL  {qty_to_trade} LUNC @ Bybit   ({sell_price}) | Rev : ${revenue_usdt:.3f}")
    print(f"   Net PnL: +${net_pnl:.4f} ({net_pct*100:.2f}%)")
    print(f"   Sisa Saldo -> Binance: ${balances['BINANCE']['USDT']:.2f} USDT | Bybit: {balances['BYBIT']['LUNC']:.0f} LUNC")
    print(f"   Akumulasi Profit: +${total_profit_usdt:.4f}\n")

async def main():
    print("Memulai Paper Trader LUNCUSDT (Ukuran Lot: $50)...")
    async with aiohttp.ClientSession() as session:
        while True:
            data = await fetch_pair_data(session)
            if data:
                simulate_execution(data)
            await asyncio.sleep(1.0)

if __name__ == "__main__":
    asyncio.run(main())
