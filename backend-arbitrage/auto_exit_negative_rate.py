import os
import time
import hmac
import hashlib
import requests
from datetime import datetime
from dotenv import load_dotenv

# Muat environment variable dari file .env
ENV_PATH = "/home/ubuntu/quantumdex-arbitrage/.env"
if os.path.exists(ENV_PATH):
    load_dotenv(ENV_PATH)
else:
    load_dotenv()

BINANCE_API_KEY = os.getenv("BINANCE_API_KEY")
BINANCE_SECRET = os.getenv("BINANCE_API_SECRET") or os.getenv("BINANCE_SECRET_KEY")

BASE_URL_FAPI = "https://fapi.binance.com"
BASE_URL_SPOT = "https://api.binance.com"

ACTIVE_SYMBOLS = ["HOTUSDT", "XVGUSDT"]

def get_signature(query_string, secret):
    return hmac.new(secret.encode('utf-8'), query_string.encode('utf-8'), hashlib.sha256).hexdigest()

def close_futures_short(symbol):
    if not BINANCE_API_KEY or not BINANCE_SECRET:
        print("[ERROR] API Key atau Secret tidak terbaca dari file .env")
        return
        
    ts = int(time.time() * 1000)
    query = f"symbol={symbol}×tamp={ts}"
    sig = get_signature(query, BINANCE_SECRET)
    headers = {"X-MBX-APIKEY": BINANCE_API_KEY}
    
    pos_res = requests.get(f"{BASE_URL_FAPI}/fapi/v2/positionRisk?{query}&signature={sig}", headers=headers).json()
    pos_amt = 0.0
    if isinstance(pos_res, list):
        for p in pos_res:
            if p['symbol'] == symbol:
                pos_amt = abs(float(p['positionAmt']))
                break
                
    if pos_amt > 0:
        order_query = f"symbol={symbol}&side=BUY&type=MARKET&quantity={pos_amt}×tamp={int(time.time() * 1000)}"
        order_sig = get_signature(order_query, BINANCE_SECRET)
        res = requests.post(f"{BASE_URL_FAPI}/fapi/v1/order?{order_query}&signature={order_sig}", headers=headers).json()
        print(f"[{datetime.now()}] EMERGENCY: Tutup Short Futures {symbol} | Respon: {res.get('status', res)}")

def close_spot_long(symbol, base_asset):
    if not BINANCE_API_KEY or not BINANCE_SECRET:
        print("[ERROR] API Key atau Secret tidak terbaca dari file .env")
        return

    ts = int(time.time() * 1000)
    query = f"timestamp={ts}"
    sig = get_signature(query, BINANCE_SECRET)
    headers = {"X-MBX-APIKEY": BINANCE_API_KEY}
    
    acc_res = requests.get(f"{BASE_URL_SPOT}/api/v3/account?{query}&signature={sig}", headers=headers).json()
    free_bal = 0.0
    for b in acc_res.get('balances', []):
        if b['asset'] == base_asset:
            free_bal = float(b['free'])
            break
            
    if free_bal > 0:
        order_query = f"symbol={symbol}&side=SELL&type=MARKET&quantity={free_bal}×tamp={int(time.time() * 1000)}"
        order_sig = get_signature(order_query, BINANCE_SECRET)
        res = requests.post(f"{BASE_URL_SPOT}/api/v3/order?{order_query}&signature={order_sig}", headers=headers).json()
        print(f"[{datetime.now()}] EMERGENCY: Jual Spot Fisik {symbol} | Respon: {res.get('status', res)}")

def monitor_and_guard():
    print(f"[{datetime.now()}] Pengawal Auto-Exit Aktif. Memantau {ACTIVE_SYMBOLS} via .env...")
    headers = {"User-Agent": "Mozilla/5.0"}

    for sym in ACTIVE_SYMBOLS:
        try:
            res = requests.get(f"{BASE_URL_FAPI}/fapi/v1/premiumIndex?symbol={sym}", headers=headers, timeout=5).json()
            rate = float(res.get('lastFundingRate', 0))
            rate_pct = rate * 100
            
            print(f"[{datetime.now()}] {sym} Rate: {rate_pct:+.4f}%")

            if rate <= 0.0:
                print(f"\n[ALERT] Rate {sym} berbalik minus/nol ({rate_pct:+.4f}%). Memulai penutupan darurat...")
                base = sym.replace("USDT", "")
                close_futures_short(sym)
                close_spot_long(sym, base)
                print(f"[DONE] Posisi {sym} berhasil dinetralkan.\n")
        except Exception as e:
            print(f"Error checking {sym}: {e}")

if __name__ == "__main__":
    monitor_and_guard()
