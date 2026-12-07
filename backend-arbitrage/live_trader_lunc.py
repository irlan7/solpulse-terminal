import os
import time
import hmac
import hashlib
import requests
import psycopg2
from decimal import Decimal
from dotenv import load_dotenv

load_dotenv()

BIN_KEY = os.getenv("BINANCE_API_KEY")
BIN_SEC = os.getenv("BINANCE_API_SECRET")
BYB_KEY = os.getenv("BYBIT_API_KEY")
BYB_SEC = os.getenv("BYBIT_API_SECRET")

SYMBOL = "LUNCUSDT"
LOT_USD = Decimal("10.0")          # Ukuran posisi mikro $10
MIN_NET_SPREAD = Decimal("0.0030") # Minimal Net Profit 0.30%
MAX_DAILY_LOSS_USD = Decimal("1.0")

# Setup Koneksi CockroachDB
conn = psycopg2.connect(dbname="arbitrage_engine", user="root", host="127.0.0.1", port=26257, sslmode="disable")
conn.autocommit = True
cur = conn.cursor()

def get_binance_signature(query_str):
    return hmac.new(BIN_SEC.encode('utf-8'), query_str.encode('utf-8'), hashlib.sha256).hexdigest()

def get_bybit_signature(timestamp, payload_str):
    param_str = str(timestamp) + BYB_KEY + "5000" + payload_str
    return hmac.new(BYB_SEC.encode('utf-8'), param_str.encode('utf-8'), hashlib.sha256).hexdigest()

def get_binance_usdt_balance():
    try:
        ts = int(time.time() * 1000)
        query = f"timestamp={ts}"
        sig = get_binance_signature(query)
        headers = {"X-MBX-APIKEY": BIN_KEY}
        res = requests.get(f"https://api.binance.com/api/v3/account?{query}&signature={sig}", headers=headers, timeout=3)
        if res.status_code == 200:
            for b in res.json().get('balances', []):
                if b.get('asset') == 'USDT':
                    return Decimal(str(b.get('free', '0')))
    except Exception as e:
        print(f"⚠️ [BINANCE BALANCE ERROR] {e}")
    return Decimal("0.0")

def get_bybit_lunc_balance():
    try:
        ts = int(time.time() * 1000)
        query = "accountType=UNIFIED"
        sig = get_bybit_signature(ts, query)
        headers = {
            "X-BAPI-API-KEY": BYB_KEY,
            "X-BAPI-SIGN": sig,
            "X-BAPI-TIMESTAMP": str(ts),
            "X-BAPI-RECV-WINDOW": "5000"
        }
        res = requests.get(f"https://api.bybit.com/v5/account/wallet-balance?{query}", headers=headers, timeout=3)
        if res.status_code == 200:
            data = res.json().get('result', {}).get('list', [])
            if data:
                for c in data[0].get('coin', []):
                    if c.get('coin') == 'LUNC':
                        return Decimal(str(c.get('walletBalance', '0')))
    except Exception as e:
        print(f"⚠️ [BYBIT BALANCE ERROR] {e}")
    return Decimal("0.0")

def get_live_ticker():
    try:
        r_bin = requests.get("https://api.binance.com/api/v3/ticker/bookTicker?symbol=" + SYMBOL, timeout=3).json()
        r_byb = requests.get("https://api.bybit.com/v5/market/tickers?category=spot&symbol=" + SYMBOL, timeout=3).json()
        byb_item = r_byb["result"]["list"][0]
        return {
            "bin_ask": Decimal(r_bin["askPrice"]),
            "bin_ask_qty": Decimal(r_bin["askQty"]),
            "byb_bid": Decimal(byb_item["bid1Price"]),
            "byb_bid_qty": Decimal(byb_item["bid1Size"])
        }
    except Exception as e:
        return None

def execute_live_cycle(prices):
    buy_p = prices["bin_ask"]
    sell_p = prices["byb_bid"]

    # 1. Validasi Kedalaman Order Book
    if (buy_p * prices["bin_ask_qty"] < LOT_USD) or (sell_p * prices["byb_bid_qty"] < LOT_USD):
        return

    # 2. Validasi Spread
    gross = (sell_p - buy_p) / buy_p
    net = gross - Decimal("0.002")  # Fee taker 0.1% + 0.1%
    if net < MIN_NET_SPREAD:
        return

    qty = int(LOT_USD / buy_p)

    # 3. Pre-Execution Balance Guard (Cegah Kaki Pincang)
    byb_lunc = get_bybit_lunc_balance()
    if byb_lunc < Decimal(str(qty)):
        print(f"⚠️ [SKIP TRADE] Saldo Bybit ({byb_lunc:.0f} LUNC) kurang dari kebutuhan order ({qty} LUNC). Menunggu rebalance saldo.")
        time.sleep(5)
        return

    bin_usdt = get_binance_usdt_balance()
    if bin_usdt < LOT_USD:
        print(f"⚠️ [SKIP TRADE] Saldo Binance ({bin_usdt:.2f} USDT) kurang dari kebutuhan order (${LOT_USD}). Menunggu rebalance saldo.")
        time.sleep(5)
        return

    print(f"\n🚀 [SINYAL VALID] Spread Net: +{net*100:.2f}% | Beli @ Binance ({buy_p}) -> Jual @ Bybit ({sell_p})")
    print(f"   Mengeksekusi {qty} LUNC (~${LOT_USD})...")

    # Kaki 1: Beli Market di Binance
    ts_bin = int(time.time() * 1000)
    params_bin = f"symbol={SYMBOL}&side=BUY&type=MARKET&quantity={qty}&timestamp={ts_bin}"
    sig_bin = get_binance_signature(params_bin)
    h_bin = {"X-MBX-APIKEY": BIN_KEY}

    res_bin = requests.post(f"https://api.binance.com/api/v3/order?{params_bin}&signature={sig_bin}", headers=h_bin)
    d_bin = res_bin.json()

    if res_bin.status_code != 200:
        print(f"❌ [GAGAL KAKI 1 - BINANCE] {d_bin}")
        return

    # Kaki 2: Jual Market di Bybit
    ts_byb = int(time.time() * 1000)
    body_byb = f'{{"category":"spot","symbol":"{SYMBOL}","side":"Sell","orderType":"Market","qty":"{qty}"}}'
    sig_byb = get_bybit_signature(ts_byb, body_byb)
    h_byb = {
        "X-BAPI-API-KEY": BYB_KEY,
        "X-BAPI-SIGN": sig_byb,
        "X-BAPI-TIMESTAMP": str(ts_byb),
        "X-BAPI-RECV-WINDOW": "5000",
        "Content-Type": "application/json"
    }

    res_byb = requests.post("https://api.bybit.com/v5/order/create", headers=h_byb, data=body_byb)
    d_byb = res_byb.json()

    if res_byb.status_code != 200 or d_byb.get("retCode") != 0:
        print(f"🚨 [CRITICAL ALERT] Kaki 1 sukses tapi Kaki 2 GAGAL di Bybit: {d_byb}")
        print("   Eksekusi dihentikan untuk melindungi residual inventory.")
        exit(1)

    # Catat Jurnal Riil ke CockroachDB
    cur.execute("""
        INSERT INTO arbitrage_journal 
        (pair, route, buy_venue, sell_venue, buy_price, sell_price, trade_qty, cost_usd, revenue_usd, net_pnl, net_spread_pct, is_paper)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, false)
    """, (SYMBOL, "BIN->BYB", "BINANCE", "BYBIT", buy_p, sell_p, qty, LOT_USD, LOT_USD * (1 + net), LOT_USD * net, net * 100))

    print(f"✅ [SUKSES LIVE TRADE] Net Profit: +${LOT_USD * net:.4f}. Data tercatat di database.\n")
    time.sleep(10) # Jeda pendingin

def main():
    print("=== LIVE ARBITRAGE WORKER READY (SAFETY LOT: $10 + BALANCE GUARD) ===")
    while True:
        p = get_live_ticker()
        if p:
            execute_live_cycle(p)
        time.sleep(1.5)

if __name__ == "__main__":
    main()
