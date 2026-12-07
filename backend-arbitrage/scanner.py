import asyncio
import aiohttp
import time
from decimal import Decimal

TAKER_FEE_PCT = Decimal("0.002")      # Total taker fee 0.2% (0.1% buy + 0.1% sell)
MIN_PROFIT_PCT = Decimal("0.0015")    # Net profit minimal 0.15%
MIN_NOTIONAL_USD = Decimal("50.0")    # Filter likuiditas minimal $50 di best level
SCAN_INTERVAL_SEC = 2.0

async def fetch_binance_tickers(session):
    url = "https://api.binance.com/api/v3/ticker/bookTicker"
    try:
        async with session.get(url, timeout=5) as resp:
            if resp.status == 200:
                data = await resp.json()
                return {
                    item["symbol"]: {
                        "bid": Decimal(item["bidPrice"]),
                        "bid_qty": Decimal(item["bidQty"]),
                        "ask": Decimal(item["askPrice"]),
                        "ask_qty": Decimal(item["askQty"])
                    }
                    for item in data if item["symbol"].endswith("USDT") and Decimal(item["bidPrice"]) > 0
                }
    except Exception:
        pass
    return {}

async def fetch_bybit_tickers(session):
    url = "https://api.bybit.com/v5/market/tickers?category=spot"
    try:
        async with session.get(url, timeout=5) as resp:
            if resp.status == 200:
                res = await resp.json()
                tickers = res.get("result", {}).get("list", [])
                return {
                    item["symbol"]: {
                        "bid": Decimal(item["bid1Price"]),
                        "bid_qty": Decimal(item["bid1Size"]),
                        "ask": Decimal(item["ask1Price"]),
                        "ask_qty": Decimal(item["ask1Size"])
                    }
                    for item in tickers if item["symbol"].endswith("USDT") and Decimal(item["bid1Price"]) > 0
                }
    except Exception:
        pass
    return {}

def evaluate_pair(symbol, buy_venue, buy_data, sell_venue, sell_data):
    buy_price = buy_data["ask"]
    buy_qty = buy_data["ask_qty"]
    sell_price = sell_data["bid"]
    sell_qty = sell_data["bid_qty"]

    # Filter 1: Validasi Notional Depth Minimal $50
    buy_notional = buy_price * buy_qty
    sell_notional = sell_price * sell_qty
    if buy_notional < MIN_NOTIONAL_USD or sell_notional < MIN_NOTIONAL_USD:
        return

    # Filter 2: Hitung Spread & Net Profit
    if sell_price > buy_price:
        gross_pct = (sell_price - buy_price) / buy_price
        net_pct = gross_pct - TAKER_FEE_PCT
        if net_pct >= MIN_PROFIT_PCT:
            max_trade_usd = min(buy_notional, sell_notional)
            print(f"🔥 [{time.strftime('%H:%M:%S')}] {symbol} | Beli @ {buy_venue} ({buy_price}) -> Jual @ {sell_venue} ({sell_price}) | Gross: {gross_pct*100:+.2f}% | Est. Net: +{net_pct*100:.2f}% | Max Cap: ${max_trade_usd:.2f}")

async def main():
    print("Memulai scanner terfilter (Minimal Likuiditas $50)...")
    async with aiohttp.ClientSession() as session:
        while True:
            t0 = time.time()
            bin_task = fetch_binance_tickers(session)
            byb_task = fetch_bybit_tickers(session)

            bin_data, byb_data = await asyncio.gather(bin_task, byb_task)
            common = set(bin_data.keys()) & set(byb_data.keys())

            for sym in common:
                # Rute Binance -> Bybit
                evaluate_pair(sym, "BINANCE", bin_data[sym], "BYBIT", byb_data[sym])
                # Rute Bybit -> Binance
                evaluate_pair(sym, "BYBIT", byb_data[sym], "BINANCE", bin_data[sym])

            elapsed = time.time() - t0
            await asyncio.sleep(max(0.1, SCAN_INTERVAL_SEC - elapsed))

if __name__ == "__main__":
    asyncio.run(main())
