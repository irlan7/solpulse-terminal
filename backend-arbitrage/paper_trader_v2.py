import asyncio
import aiohttp
import time
from decimal import Decimal

# Saldo Virtual Awal (Kedua bursa memegang USDT & Token)
balances = {
    "BINANCE": {"USDT": Decimal("250.0"), "LUNC": Decimal("5650000.0")},
    "BYBIT":   {"USDT": Decimal("250.0"), "LUNC": Decimal("5650000.0")}
}

TRADE_SIZE_USD = Decimal("50.0")
TAKER_FEE_PCT = Decimal("0.001")      # 0.1%
MIN_NET_SPREAD = Decimal("0.002")     # Minimum net profit 0.20%
COOLDOWN_SEC = 3.0
last_trade_time = 0.0

total_pnl = Decimal("0.0")
total_trades = 0

async def fetch_prices(session):
    url_bin = "https://api.binance.com/api/v3/ticker/bookTicker?symbol=LUNCUSDT"
    url_byb = "https://api.bybit.com/v5/market/tickers?category=spot&symbol=LUNCUSDT"
    try:
        async with session.get(url_bin) as r1, session.get(url_byb) as r2:
            d1 = await r1.json()
            d2 = await r2.json()
            byb_item = d2.get("result", {}).get("list", [])[0]
            return {
                "bin_bid": Decimal(d1["bidPrice"]), "bin_bid_qty": Decimal(d1["bidQty"]),
                "bin_ask": Decimal(d1["askPrice"]), "bin_ask_qty": Decimal(d1["askQty"]),
                "byb_bid": Decimal(byb_item["bid1Price"]), "byb_bid_qty": Decimal(byb_item["bid1Size"]),
                "byb_ask": Decimal(byb_item["ask1Price"]), "byb_ask_qty": Decimal(byb_item["ask1Size"])
            }
    except Exception:
        return None

def execute_leg(route_name, buy_venue, sell_venue, buy_price, buy_qty_cap, sell_price, sell_qty_cap):
    global last_trade_time, total_pnl, total_trades
    
    # Cek kedalaman minimum
    if (buy_price * buy_qty_cap < TRADE_SIZE_USD) or (sell_price * sell_qty_cap < TRADE_SIZE_USD):
        return False

    gross_pct = (sell_price - buy_price) / buy_price
    net_pct = gross_pct - (TAKER_FEE_PCT * 2)

    if net_pct < MIN_NET_SPREAD:
        return False

    qty = (TRADE_SIZE_USD / buy_price).quantize(Decimal("1"))
    cost = (qty * buy_price) * (Decimal("1") + TAKER_FEE_PCT)
    revenue = (qty * sell_price) * (Decimal("1") - TAKER_FEE_PCT)

    # Validasi kesiapan inventori
    if balances[buy_venue]["USDT"] < cost:
        return False
    if balances[sell_venue]["LUNC"] < qty:
        return False

    # Mutasi Saldo
    balances[buy_venue]["USDT"] -= cost
    balances[buy_venue]["LUNC"] += qty
    balances[sell_venue]["LUNC"] -= qty
    balances[sell_venue]["USDT"] += revenue

    trade_pnl = revenue - cost
    total_pnl += trade_pnl
    total_trades += 1
    last_trade_time = time.time()

    print(f"\n⚡ [FILL #{total_trades} | {route_name}] Net PnL: +${trade_pnl:.4f} ({net_pct*100:.2f}%)")
    print(f"   Beli @ {buy_venue}: {qty} LUNC (${cost:.2f}) | Jual @ {sell_venue}: (${revenue:.2f})")
    print(f"   [Binance] USDT: ${balances['BINANCE']['USDT']:.2f} | LUNC: {balances['BINANCE']['LUNC']:.0f}")
    print(f"   [Bybit]   USDT: ${balances['BYBIT']['USDT']:.2f} | LUNC: {balances['BYBIT']['LUNC']:.0f}")
    print(f"   Total Akumulasi PnL: +${total_pnl:.4f}")
    return True

async def main():
    print("Memulai Two-Way Arbitrage Paper Engine (LUNCUSDT)...")
    async with aiohttp.ClientSession() as session:
        while True:
            now = time.time()
            if (now - last_trade_time) >= COOLDOWN_SEC:
                data = await fetch_prices(session)
                if data:
                    # Jalur A: Beli Binance -> Jual Bybit
                    traded = execute_leg("BIN->BYB", "BINANCE", "BYBIT", 
                                         data["bin_ask"], data["bin_ask_qty"], 
                                         data["byb_bid"], data["byb_bid_qty"])
                    
                    # Jalur B: Beli Bybit -> Jual Binance (Reverse Route saat osilasi berbalik)
                    if not traded:
                        execute_leg("BYB->BIN", "BYBIT", "BINANCE", 
                                    data["byb_ask"], data["byb_ask_qty"], 
                                    data["bin_bid"], data["bin_bid_qty"])
            await asyncio.sleep(1.0)

if __name__ == "__main__":
    asyncio.run(main())
