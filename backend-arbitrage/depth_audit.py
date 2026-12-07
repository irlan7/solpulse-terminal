import asyncio
import aiohttp
from decimal import Decimal

PAIRS = ["ZILUSDT", "LUNCUSDT"]

async def check_depth():
    async with aiohttp.ClientSession() as session:
        for p in PAIRS:
            # Cek Binance (Ask/Beli)
            url_bin = f"https://api.binance.com/api/v3/depth?symbol={p}&limit=5"
            # Cek Bybit (Bid/Jual)
            url_byb = f"https://api.bybit.com/v5/market/orderbook?category=spot&symbol={p}&limit=5"
            
            async with session.get(url_bin) as r1, session.get(url_byb) as r2:
                d_bin = await r1.json()
                d_byb = await r2.json()
                
                bin_asks = d_bin.get("asks", [])
                byb_bids = d_byb.get("result", {}).get("b", [])
                
                print(f"\n================ {p} ================")
                if bin_asks:
                    price, qty = bin_asks[0]
                    notional = Decimal(price) * Decimal(qty)
                    print(f"BINANCE Best Ask : {price} | Qty: {qty} | Max Vol: ${notional:.2f}")
                if byb_bids:
                    price, qty = byb_bids[0]
                    notional = Decimal(price) * Decimal(qty)
                    print(f"BYBIT   Best Bid : {price} | Qty: {qty} | Max Vol: ${notional:.2f}")

asyncio.run(check_depth())
