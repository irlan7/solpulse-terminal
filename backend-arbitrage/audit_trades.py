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

print("=== 1. AUDIT RECENT TRADES BINANCE (LUNCUSDT) ===")
ts_bin = int(time.time() * 1000)
q_bin = f"symbol=LUNCUSDT&limit=5&timestamp={ts_bin}"
sig_bin = hmac.new(BIN_SEC.encode('utf-8'), q_bin.encode('utf-8'), hashlib.sha256).hexdigest()
r_bin = requests.get(f"https://api.binance.com/api/v3/myTrades?{q_bin}&signature={sig_bin}", headers={"X-MBX-APIKEY": BIN_KEY}).json()

if isinstance(r_bin, list):
    for t in r_bin:
        print(f"Time: {t.get('time')} | Side: {'BUY' if t.get('isBuyer') else 'SELL'} | Price: {t.get('price')} | Qty: {t.get('qty')} | QuoteQty: {t.get('quoteQty')} USDT | Fee: {t.get('commission')} {t.get('commissionAsset')}")
else:
    print(r_bin)

print("\n=== 2. AUDIT RECENT TRADES BYBIT (LUNCUSDT) ===")
ts_byb = int(time.time() * 1000)
q_byb = "category=spot&symbol=LUNCUSDT&limit=5"
param_byb = str(ts_byb) + BYB_KEY + "5000" + q_byb
sig_byb = hmac.new(BYB_SEC.encode('utf-8'), param_byb.encode('utf-8'), hashlib.sha256).hexdigest()
h_byb = {
    "X-BAPI-API-KEY": BYB_KEY,
    "X-BAPI-SIGN": sig_byb,
    "X-BAPI-TIMESTAMP": str(ts_byb),
    "X-BAPI-RECV-WINDOW": "5000"
}
r_byb = requests.get(f"https://api.bybit.com/v5/execution/list?{q_byb}", headers=h_byb).json()

trades_byb = r_byb.get('result', {}).get('list', [])
for t in trades_byb:
    print(f"Time: {t.get('execTime')} | Side: {t.get('side')} | Price: {t.get('execPrice')} | Qty: {t.get('execQty')} | Value: {t.get('execValue')} USDT | Fee: {t.get('execFee')} {t.get('feeCurrency')}")
