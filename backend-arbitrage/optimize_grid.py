import requests
import time

url = "https://api.binance.com/api/v3/klines?symbol=FDUSDUSDT&interval=1m&limit=1000"
end_time = int(time.time() * 1000)
start_time = end_time - (4500 * 60 * 1000)

candles = []
current_start = start_time
while current_start < end_time:
    res = requests.get(f"{url}&startTime={current_start}", timeout=10).json()
    if not isinstance(res, list) or not res:
        break
    for k in res:
        candles.append({"high": float(k[2]), "low": float(k[3])})
    current_start = int(res[-1][0]) + 60000
    time.sleep(0.1)

print(f"{'Target Beli':<12} | {'Target Jual':<12} | {'Spread (bps)':<14} | {'Siklus Selesai':<16} | {'Total Profit (USDT)':<20}")
print("-" * 80)

# Uji variasi rentang di sekitar median 0.9981
test_configs = [
    (0.9977, 0.9985), # Setting saat ini
    (0.9978, 0.9984), # Lebar 6 tick
    (0.9979, 0.9983), # Lebar 4 tick
    (0.9980, 0.9982), # Lebar 2 tick (BBO oscillation)
    (0.9979, 0.9984), # Lebar 5 tick
    (0.9980, 0.9983), # Lebar 3 tick
]

ORDER_QTY = 1000.0

for buy_p, sell_p in test_configs:
    state = "BUY"
    completed = 0
    for c in candles:
        if state == "BUY" and c["low"] <= buy_p:
            state = "SELL"
        elif state == "SELL" and c["high"] >= sell_p:
            state = "BUY"
            completed += 1
            
    spread_bps = (sell_p - buy_p) * 10000
    profit = completed * (sell_p - buy_p) * ORDER_QTY
    print(f"${buy_p:.4f}      | ${sell_p:.4f}      | {spread_bps:.1f} bps        | {completed:<16} | +${profit:.2f}")

