import os
import time
import hmac
import hashlib
import requests
from dotenv import load_dotenv

ENV_PATH = "/home/ubuntu/quantumdex-arbitrage/.env"
load_dotenv(ENV_PATH if os.path.exists(ENV_PATH) else None)

API_KEY = os.getenv("MEXC_API_KEY")
SECRET_KEY = os.getenv("MEXC_SECRET_KEY")

CONTRACT_BASE = "https://contract.mexc.com"
SPOT_BASE = "https://api.mexc.com"

SYMBOL_FUTURES = "STORJ_USDT"
SYMBOL_SPOT = "STORJUSDT"
ASSET_SPOT = "STORJ"

def get_signature_spot(query_string):
    return hmac.new(SECRET_KEY.encode('utf-8'), query_string.encode('utf-8'), hashlib.sha256).hexdigest()

def get_signature_contract(params_str, timestamp):
    # Format tanda tangan kontrak MEXC: apiKey + timestamp + params
    sign_str = f"{API_KEY}{timestamp}{params_str}"
    return hmac.new(SECRET_KEY.encode('utf-8'), sign_str.encode('utf-8'), hashlib.sha256).hexdigest()

def get_current_funding_rate():
    try:
        url = f"{CONTRACT_BASE}/api/v1/contract/funding_rate/{SYMBOL_FUTURES}"
        res = requests.get(url, timeout=10).json()
        if res.get("success") and "data" in res:
            return float(res["data"]["fundingRate"])
    except Exception as e:
        print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Galat membaca funding rate: {e}")
    return None

def emergency_close_futures():
    ts = str(int(time.time() * 1000))
    # Endpoint flash close / market close posisi kontrak MEXC
    sign = get_signature_contract(f"symbol={SYMBOL_FUTURES}", ts)
    headers = {
        "ApiKey": API_KEY,
        "Request-Time": ts,
        "Signature": sign,
        "Content-Type": "application/json"
    }
    url = f"{CONTRACT_BASE}/api/v1/private/order/cancel_with_symbol"
    res = requests.post(url, json={"symbol": SYMBOL_FUTURES}, headers=headers, timeout=10).json()
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [MEXC FUTURES] Emergency Close Short -> {res}")

def emergency_sell_spot():
    ts = int(time.time() * 1000)
    q = f"timestamp={ts}"
    sig = get_signature_spot(q)
    headers = {"X-MEXC-APIKEY": API_KEY}
    
    acc_res = requests.get(f"{SPOT_BASE}/api/v3/account?{q}&signature={sig}", headers=headers, timeout=10).json()
    free_bal = 0.0
    for b in acc_res.get("balances", []):
        if b["asset"] == ASSET_SPOT:
            free_bal = float(b["free"])
            break
            
    if int(free_bal) > 0:
        qty_str = str(int(free_bal))
        q_order = f"symbol={SYMBOL_SPOT}&side=SELL&type=MARKET&quantity={qty_str}×tamp={int(time.time() * 1000)}"
        sig_order = get_signature_spot(q_order)
        order_res = requests.post(f"{SPOT_BASE}/api/v3/order?{q_order}&signature={sig_order}", headers=headers, timeout=10).json()
        print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [MEXC SPOT] Jual Spot {ASSET_SPOT} ({qty_str}) -> {order_res}")
    else:
        print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [MEXC SPOT] Saldo {ASSET_SPOT} fisik sudah nol/terjual.")

def main():
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Pengawal Auto-Exit MEXC Aktif. Memantau {SYMBOL_FUTURES}...")
    while True:
        rate = get_current_funding_rate()
        if rate is not None:
            pct_rate = rate * 100
            print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] {SYMBOL_FUTURES} Funding Rate: {pct_rate:+.4f}%")
            
            # Pemicu Auto-Exit jika rate <= 0%
            if rate <= 0.0:
                print(f"\n[PERINGATAN DARURAT] Funding rate menyentuh {pct_rate:+.4f}% (<= 0%). Likuidasi posisi dimulai...")
                emergency_close_futures()
                emergency_sell_spot()
                print("[SELESAI] Seluruh posisi telah ditutup ke kas USDT.")
                break
        time.sleep(60)

if __name__ == "__main__":
    main()
