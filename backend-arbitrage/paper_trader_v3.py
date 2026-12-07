import asyncio
import aiohttp
import time
import psycopg2
from decimal import Decimal

# Saldo Dummy Awal
balances = {
    "BINANCE": {"USDT": Decimal("250.0"), "LUNC": Decimal("5650000.0")},
    "BYBIT":   {"USDT": Decimal("250.0"), "LUNC": Decimal("5650000.0")},
    "MEXC":    {"USDT": Decimal("250.0"), "LUNC": Decimal("5650000.0")}
}

TRADE_SIZE_USD = Decimal("50.0")
TAKER_FEE_PCT = Decimal("0.001")      # 0.1% per leg (0.2% round-trip)
MIN_NET_SPREAD = Decimal("0.002")     # Minimal Net Profit 0.20%
COOLDOWN_SEC = 2.0
last_trade_time = 0.0

# Setup Koneksi CockroachDB Lokal
try:
    conn = psycopg2.connect(
        dbname="arbitrage_engine",
        user="root",
        host="127.0.0.1",
        port=26257,
        sslmode="disable"
    )
    conn.autocommit = True
    cursor = conn.cursor()
    print(">> [Database] Terhubung ke CockroachDB (arbitrage_engine)")
except Exception as e:
    print(f">> [Database Warning] Tidak dapat terhubung ke DB: {e}. Tetap berjalan in-memory.")
    conn, cursor = None, None

def log_trade_db(pair, route, buy_venue, sell_venue, buy_price, sell_price, qty, cost, rev, net_pnl, net_spread):
    if cursor:
        try:
            cursor.execute("""
                INSERT INTO arbitrage_journal 
                (pair, route, buy_venue, sell_venue, buy_price, sell_price, trade_qty, cost_usd, revenue_usd, net_pnl, net_spread_pct, is_paper)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, true)
            """, (pair, route, buy_venue, sell_venue, buy_price, sell_price, qty, cost, rev, net_pnl, net_spread))
        except Exception as e:
            print(f">> [DB Insert Error] {e}")

async def fetch_all_tickers(session):
    urls = {
        "BINANCE": "https://api.binance.com/api/v3/ticker/bookTicker?symbol=LUNCUSDT",
        "BYBIT": "https://api.bybit.com/v5/market/tickers?category=spot&symbol=LUNCUSDT",
        "MEXC": "https://api.mexc.com/api/v3/ticker/bookTicker?symbol=LUNCUSDT"
    }
    data = {}
    for venue, url in urls.items():
        try:
            async with session.get(url, timeout=3) as resp:
                res = await resp.json()
                if venue == "BINANCE":
                    data["BINANCE"] = {
                        "bid": Decimal(res["bidPrice"]), "bid_qty": Decimal(res["bidQty"]),
                        "ask": Decimal(res["askPrice"]), "ask_qty": Decimal(res["askQty"])
                    }
                elif venue == "BYBIT":
                    item = res.get("result", {}).get("list", [])[0]
                    data["BYBIT"] = {
                        "bid": Decimal(item["bid1Price"]), "bid_qty": Decimal(item["bid1Size"]),
                        "ask": Decimal(item["ask1Price"]), "ask_qty": Decimal(item["ask1Size"])
                    }
                elif venue == "MEXC":
                    data["MEXC"] = {
                        "bid": Decimal(res["bidPrice"]), "bid_qty": Decimal(res["bidQty"]),
                        "ask": Decimal(res["askPrice"]), "ask_qty": Decimal(res["askQty"])
                    }
        except Exception:
            pass
    return data

def try_execute(pair, buy_v, sell_v, buy_price, buy_qty, sell_price, sell_qty):
    global last_trade_time

    # Validasi likuiditas notional minimal $50
    if (buy_price * buy_qty < TRADE_SIZE_USD) or (sell_price * sell_qty < TRADE_SIZE_USD):
        return False

    gross_pct = (sell_price - buy_price) / buy_price
    net_pct = gross_pct - (TAKER_FEE_PCT * 2)

    if net_pct < MIN_NET_SPREAD:
        return False

    qty = (TRADE_SIZE_USD / buy_price).quantize(Decimal("1"))
    cost = (qty * buy_price) * (Decimal("1") + TAKER_FEE_PCT)
    rev = (qty * sell_price) * (Decimal("1") - TAKER_FEE_PCT)

    # Validasi saldo
    if balances[buy_v]["USDT"] < cost or balances[sell_v]["LUNC"] < qty:
        return False

    # Eksekusi transaksi & mutasi saldo
    balances[buy_v]["USDT"] -= cost
    balances[buy_v]["LUNC"] += qty
    balances[sell_v]["LUNC"] -= qty
    balances[sell_v]["USDT"] += rev

    net_pnl = rev - cost
    last_trade_time = time.time()

    print(f"\n⚡ [{time.strftime('%H:%M:%S')}] {buy_v} -> {sell_v} | Net PnL: +${net_pnl:.4f} ({net_pct*100:.2f}%)")
    print(f"   Beli @ {buy_v}: {qty} LUNC (${cost:.2f}) | Jual @ {sell_v}: (${rev:.2f})")
    print(f"   Status Saldo:")
    for v in ["BINANCE", "BYBIT", "MEXC"]:
        print(f"     [{v:7}] USDT: ${balances[v]['USDT']:7.2f} | LUNC: {balances[v]['LUNC']:.0f}")

    log_trade_db(pair, f"{buy_v}->{sell_v}", buy_v, sell_v, buy_price, sell_price, qty, cost, rev, net_pnl, net_pct * 100)
    return True

async def main():
    print("Memulai Engine Arbitrase Multi-CEX (Binance, Bybit, MEXC)...")
    venues = ["BINANCE", "BYBIT", "MEXC"]
    
    async with aiohttp.ClientSession() as session:
        while True:
            now = time.time()
            if (now - last_trade_time) >= COOLDOWN_SEC:
                data = await fetch_all_tickers(session)
                executed = False
                
                # Uji semua kemungkinan permutasi rute (6 kombinasi)
                for buy_v in venues:
                    for sell_v in venues:
                        if buy_v == sell_v:
                            continue
                        if buy_v in data and sell_v in data:
                            b_data = data[buy_v]
                            s_data = data[sell_v]
                            if try_execute("LUNCUSDT", buy_v, sell_v, 
                                           b_data["ask"], b_data["ask_qty"], 
                                           s_data["bid"], s_data["bid_qty"]):
                                executed = True
                                break
                    if executed:
                        break
            await asyncio.sleep(1.0)

if __name__ == "__main__":
    asyncio.run(main())
