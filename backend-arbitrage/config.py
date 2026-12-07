import os

DB_CONFIG = {
    "dbname": "arbitrage_engine",
    "user": "root",  # atau user yang kamu siapkan
    "host": "127.0.0.1",
    "port": 26257,
    "sslmode": "require",
    "sslrootcert": "/home/ubuntu/certs/ca.crt",      # sesuaikan path certs cockroach kamu
    "sslcert": "/home/ubuntu/certs/client.root.crt",
    "sslkey": "/home/ubuntu/certs/client.root.key"
}

# Jika CockroachDB kamu berjalan insecure di internal host:
# DB_CONFIG = {"dbname": "arbitrage_engine", "user": "root", "host": "127.0.0.1", "port": 26257}

PAIRS = ["SOLUSDT", "SUIUSDT", "NEARUSDT"]
MIN_NET_PROFIT_USDT = 0.50
MAX_LATENCY_SEC = 1.0
