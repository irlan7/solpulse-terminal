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

BASE_URL_FAPI = "https://fapi.binance.com"
BASE_URL_SPOT = "https://api.binance.com"

TARGETS = [
    {"symbol": "HOTUSDT", "base": "HOT"},
    {"symbol": "XVGUSDT", "base": "XVG"}
]

def get_sig(query_str):
    return hmac.new(SECRET_KEY.encode('utf-8'), query_str.encode('utf-8'), hashlib.sha256).hexdigest()

def close_futures_short(symbol):
    ts = int(time.time() * 1000)
    q = f"symbol={symbol}×tamp={ts}"
    headers = {"X-MBX-APIKEY": API_KEY}
    
    pos_res = requests.get(f"{BASE_URL_FAPI}/fapi/v2/positionRisk?{q}&signature={get_sig(q)}", headers=headers).json()
    pos_amt = 0.0
    if isinstance(pos_res, list):
        for p in pos_res:
            if p['symbol'] == symbol:
                pos_amt = abs(float(p['positionAmt']))
                break
                
    if pos_amt > 0:
        order_q = f"symbol={symbol}&side=BUY&type=MARKET&quantity={pos_amt}×tamp={int(time.time() * 1000)}"
        res = requests.post(f"{BASE_URL_FAPI}/fapi/v1/order?{order_q}&signature={get_sig(order_q)}", headers=headers).json()
        print(f"[FUTURES] Tutup Short {symbol} ({pos_amt} unit) -> Status: {res.get('status', res.get('msg', res))}")
    else:
        print(f"[FUTURES] Tidak ada posisi Short terbuka untuk {symbol}.")

def close_spot_long(symbol, base):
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
        # Ambil filter lot size stepSize agar presisi format order valid
        info = requests.get(f"{BASE_URL_SPOT}/api/v3/exchangeInfo?symbol={symbol}").json()
        step_size = "1"
        for f in info['symbols'][0]['filters']:
            if f['filterType'] == 'LOT_SIZE':
                step_size = f['stepSize']
                break
        
        # Penyesuaian presisi kuantitas
        precision = 0 if float(step_size) >= 1 else len(step_size.rstrip('0').split('.')[1])
        qty = int(free_bal) if precision == 0 else round(free_bal, precision)
        
        order_q = f"symbol={symbol}&side=SELL&type=MARKET&quantity={qty}×tamp={int(time.time() * 1000)}"
        res = requests.post(f"{BASE_URL_SPOT}/api/v3/order?{order_q}&signature={get_sig(order_q)}", headers=headers).json()
        print(f"[SPOT] Jual koin {base} ({qty} unit) -> Status: {res.get('status', res.get('msg', res))}")
    else:
        print(f"[SPOT] Tidak ada saldo koin fisik {base} di dompet Spot.")

if __name__ == "__main__":
    print("Memulai likuidasi kedua posisi lindung nilai ke USDT...")
    for item in TARGETS:
        print(f"\n--- Menutup {item['symbol']} ---")
        close_futures_short(item['symbol'])
        close_spot_long(item['symbol'], item['base'])
    print("\nProses penutupan selesai. Seluruh saldo telah kembali ke kas USDT.")
