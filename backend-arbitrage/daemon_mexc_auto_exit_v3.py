import os
import math
import time
import hmac
import hashlib
import requests
from decimal import Decimal, ROUND_DOWN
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

NEGATIVE_THRESHOLD = 0.0
CONSECUTIVE_REQUIRED = 3
POLL_INTERVAL_SEC = 30
MAX_RECONCILIATION_ATTEMPTS = 5

def get_signature_spot(query_string: str) -> str:
    return hmac.new(SECRET_KEY.encode('utf-8'), query_string.encode('utf-8'), hashlib.sha256).hexdigest()

def get_signature_contract(params_str: str, timestamp: str) -> str:
    sign_str = f"{API_KEY}{timestamp}{params_str}"
    return hmac.new(SECRET_KEY.encode('utf-8'), sign_str.encode('utf-8'), hashlib.sha256).hexdigest()

def get_current_funding_rate():
    url = f"{CONTRACT_BASE}/api/v1/contract/funding_rate/{SYMBOL_FUTURES}"
    try:
        res = requests.get(url, timeout=8)
        if res.status_code != 200:
            return None
        data = res.json()
        if not isinstance(data, dict) or not data.get("success"):
            return None
        payload = data.get("data")
        if not isinstance(payload, dict):
            return None
        raw_val = payload.get("fundingRate")
        if raw_val is None or isinstance(raw_val, bool):
            return None
        val = float(raw_val)
        if math.isnan(val) or math.isinf(val):
            return None
        return val
    except Exception:
        return None

def get_open_futures_position():
    ts = str(int(time.time() * 1000))
    params = f"symbol={SYMBOL_FUTURES}"
    sig = get_signature_contract(params, ts)
    headers = {
        "ApiKey": API_KEY,
        "Request-Time": ts,
        "Signature": sig,
        "Content-Type": "application/json"
    }
    url = f"{CONTRACT_BASE}/api/v1/private/position/open_positions"
    try:
        res = requests.get(url, params={"symbol": SYMBOL_FUTURES}, headers=headers, timeout=8).json()
        if res.get("success") is True and isinstance(res.get("data"), list):
            for pos in res["data"]:
                if pos.get("symbol") == SYMBOL_FUTURES:
                    hold_vol = float(pos.get("holdVol", 0))
                    if hold_vol > 0:
                        return hold_vol
            return 0.0
    except Exception:
        pass
    return None

def execute_close_futures(vol_to_close: float) -> bool:
    ts = str(int(time.time() * 1000))
    payload = {
        "symbol": SYMBOL_FUTURES,
        "side": 4,
        "type": 5,
        "vol": vol_to_close,
        "openType": 1
    }
    params_str = f"openType=1&side=4&symbol={SYMBOL_FUTURES}&type=5&vol={vol_to_close}"
    sig = get_signature_contract(params_str, ts)
    headers = {
        "ApiKey": API_KEY,
        "Request-Time": ts,
        "Signature": sign,
        "Content-Type": "application/json"
    }
    url = f"{CONTRACT_BASE}/api/v1/private/order/submit"
    try:
        res = requests.post(url, json=payload, headers=headers, timeout=8).json()
        return res.get("success") is True
    except Exception:
        return False

def get_spot_lot_filter():
    try:
        res = requests.get(f"{SPOT_BASE}/api/v3/exchangeInfo?symbol={SYMBOL_SPOT}", timeout=8).json()
        for sym in res.get("symbols", []):
            if sym.get("symbol") == SYMBOL_SPOT:
                precision = int(sym.get("baseAssetPrecision", 2))
                min_quote = 1.0
                for f in sym.get("filters", []):
                    if f.get("filterType") in ["MIN_NOTIONAL", "NOTIONAL"]:
                        min_quote = float(f.get("minNotional", 1.0))
                return precision, min_quote
    except Exception:
        pass
    return 2, 1.0

def get_spot_free_balance():
    ts = int(time.time() * 1000)
    q = f"timestamp={ts}"
    headers = {"X-MEXC-APIKEY": API_KEY}
    url = f"{SPOT_BASE}/api/v3/account?{q}&signature={get_signature_spot(q)}"
    try:
        res = requests.get(url, headers=headers, timeout=8).json()
        if "balances" in res:
            for b in res["balances"]:
                if b.get("asset") == ASSET_SPOT:
                    return Decimal(str(b.get("free", "0")))
            return Decimal("0")
    except Exception:
        pass
    return None

def execute_sell_spot(balance: Decimal, precision: int, min_notional: float) -> bool:
    step = Decimal(str(10 ** (-precision)))
    qty = balance.quantize(step, rounding=ROUND_DOWN)
    try:
        ticker = requests.get(f"{SPOT_BASE}/api/v3/ticker/price?symbol={SYMBOL_SPOT}", timeout=5).json()
        current_price = float(ticker.get("price", 0))
    except Exception:
        current_price = 0.0

    notional_val = float(qty) * current_price
    if notional_val < min_notional:
        return True

    qty_str = f"{qty:.{precision}f}".rstrip('0').rstrip('.') if '.' in f"{qty:.{precision}f}" else str(qty)
    ts = int(time.time() * 1000)
    q_order = f"symbol={SYMBOL_SPOT}&side=SELL&type=MARKET&quantity={qty_str}×tamp={ts}"
    sig = get_signature_spot(q_order)
    headers = {"X-MEXC-APIKEY": API_KEY}
    url = f"{SPOT_BASE}/api/v3/order?{q_order}&signature={sig}"
    try:
        res = requests.post(url, headers=headers, timeout=8).json()
        return "orderId" in res
    except Exception:
        return False

def reconcile_dual_leg_closure():
    precision, min_notional = get_spot_lot_filter()
    for attempt in range(1, MAX_RECONCILIATION_ATTEMPTS + 1):
        fut_pos = get_open_futures_position()
        if fut_pos is not None and fut_pos > 0:
            execute_close_futures(fut_pos)
        
        spot_bal = get_spot_free_balance()
        if spot_bal is not None and spot_bal > 0:
            execute_sell_spot(spot_bal, precision, min_notional)
            
        time.sleep(4)
        
        final_fut = get_open_futures_position()
        final_spot = get_spot_free_balance()
        
        fut_clean = (final_fut == 0.0)
        spot_clean = (final_spot is not None) and ((final_spot == Decimal("0")) or (float(final_spot) * 0.02 < min_notional))
            
        if fut_clean and spot_clean:
            print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [EXIT_CONFIRMED] Rekonsiliasi tuntas! Tertutup 100% ke USDT.")
            return True

    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [MANUAL_INTERVENTION_REQUIRED] Periksa bursa secara manual!")
    return False

def main():
    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Pengawal Auto-Exit v3 Siaga. Instrumen: {SYMBOL_FUTURES} / {SYMBOL_SPOT}")
    negative_hits = 0
    while True:
        rate = get_current_funding_rate()
        if rate is None:
            pass
        else:
            pct = rate * 100
            print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Rate {SYMBOL_FUTURES}: {pct:+.4f}% | Hits: {negative_hits}/{CONSECUTIVE_REQUIRED}")
            if rate <= NEGATIVE_THRESHOLD:
                negative_hits += 1
                if negative_hits >= CONSECUTIVE_REQUIRED:
                    print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] [TRIGGER ACTIVATED] Memulai rekonsiliasi exit...")
                    reconcile_dual_leg_closure()
                    break
            else:
                negative_hits = 0
        time.sleep(POLL_INTERVAL_SEC)

if __name__ == "__main__":
    main()
