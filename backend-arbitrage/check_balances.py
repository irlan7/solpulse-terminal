import os
import time
import hmac
import hashlib
import requests
from dotenv import load_dotenv

load_dotenv()

BIN_KEY = os.getenv("BINANCE_API_KEY")
BIN_SEC = os.getenv("BINANCE_API_SECRET")
BYB_KEY = os.getenv("BYBIT_API_KEY")
BYB_SEC = os.getenv("BYBIT_API_SECRET")

def check_binance():
    ts = int(time.time() * 1000)
    query = f"timestamp={ts}"
    sig = hmac.new(BIN_SEC.encode('utf-8'), query.encode('utf-8'), hashlib.sha256).hexdigest()
    headers = {"X-MBX-APIKEY": BIN_KEY}
    res = requests.get(f"https://api.binance.com/api/v3/account?{query}&signature={sig}", headers=headers)
    if res.status_code == 200:
        balances = {b['asset']: b['free'] for b in res.json()['balances'] if float(b['free']) > 0}
        print(">> [Binance Saldo Aktif]:", balances)
    else:
        print(">> [Binance Error]:", res.text)

def check_bybit():
    ts = int(time.time() * 1000)
    query = "accountType=UNIFIED"
    param_str = str(ts) + BYB_KEY + "5000" + query
    sig = hmac.new(BYB_SEC.encode('utf-8'), param_str.encode('utf-8'), hashlib.sha256).hexdigest()
    headers = {
        "X-BAPI-API-KEY": BYB_KEY,
        "X-BAPI-SIGN": sig,
        "X-BAPI-TIMESTAMP": str(ts),
        "X-BAPI-RECV-WINDOW": "5000"
    }
    res = requests.get(f"https://api.bybit.com/v5/account/wallet-balance?{query}", headers=headers)
    if res.status_code == 200:
        data = res.json().get('result', {}).get('list', [])
        coins = {}
        if data:
            coins = {c['coin']: c['walletBalance'] for c in data[0].get('coin', []) if float(c.get('walletBalance', 0)) > 0}
        print(">> [Bybit Saldo Aktif]:", coins)
    else:
        print(">> [Bybit Error]:", res.text)

if __name__ == "__main__":
    check_binance()
    check_bybit()
