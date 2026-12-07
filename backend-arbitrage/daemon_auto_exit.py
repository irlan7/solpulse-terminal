import os
import time
import requests
from datetime import datetime
from dotenv import load_dotenv
import auto_exit_negative_rate as core

# Load environment
ENV_PATH = "/home/ubuntu/quantumdex-arbitrage/.env"
if os.path.exists(ENV_PATH):
    load_dotenv(ENV_PATH)
else:
    load_dotenv()

INTERVAL_SECONDS = 60  # Cek setiap 1 menit

def run_loop():
    print(f"[{datetime.now()}] DAEMON AUTO-EXIT AKTIF. Memeriksa setiap {INTERVAL_SECONDS} detik...")
    while True:
        try:
            core.monitor_and_guard()
        except Exception as e:
            print(f"[{datetime.now()}] Error pada iterasi: {e}")
        time.sleep(INTERVAL_SECONDS)

if __name__ == "__main__":
    run_loop()
