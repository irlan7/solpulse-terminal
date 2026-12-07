import os
import time
import hmac
import hashlib
import requests
from dotenv import load_dotenv

ENV_PATH = "/home/ubuntu/quantumdex-arbitrage/.env"
if os.path.exists(ENV_PATH):
    load_dotenv(ENV_PATH)
else:
    load_dotenv()

API_KEY = os.getenv("BINANCE_API_KEY")
SECRET_KEY = os.getenv("BINANCE_API_SECRET") or os.getenv("BINANCE_SECRET_KEY")
BASE_URL_SPOT = "https://api.binance.com"

TARGETS = [
    {"symbol": "HOTUSDT", "base": "HOT"},
    {"symbol": "XVGUSDT", "base": "XVG"}
]

def get_sig(query_str):
    return hmac.new(SECRET_KEY.encode('utf-8'), query_str.encode('utf-8'), hashlib.sha256).hexdigest()

def sell_spot_asset(symbol, base):
    ts = int(time.time() * 1000)
    q = f"timestamp={ts}"
    headers = {"X-MBX-APIKEY": API_KEY}
    
    acc_res = requests.get(f"{BASE_URL_SPOT}/api/v3/account?{q}&signature={get_sig(q)}", headers=headers).json()
    free_bal = 0.0
    for b in acc_res.get('balances', []):
        if b['asset'] == base:
            free_bal = float(b['free'])
            break
            
    if free_bal > 0:
        # HOT dan XVG memiliki stepSize 1.0 (bilangan bulat murni tanpa desimal)
        qty_str = str(int(free_bal))
        
        params = {
            "symbol": symbol,
            "side": "SELL",
            "type": "MARKET",
            "quantity": qty_str,
            "timestamp": int(time.time() * 1000)
        }
        query_string = "&".join([f"{k}={v}" for k, v in params.items()])
        sig = get_sig(query_string)
        
        res = requests.post(f"{BASE_URL_SPOT}/api/v3/order?{query_string}&signature={sig}", headers=headers).json()
        print(f"[SPOT] Jual {base} | Jumlah: {qty_str} | Status: {res.get('status', res.get('msg', res))}")
    else:
        print(f"[SPOT] Saldo {base} kosong.")

if __name__ == "__main__":
    print("Mengeksekusi likuidasi Spot HOT dan XVG ke USDT...")
    for item in TARGETS:
        sell_spot_asset(item['symbol'], item['base'])
