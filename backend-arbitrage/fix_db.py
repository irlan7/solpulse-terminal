with open('/home/ubuntu/quantumdex-arbitrage/paper_trade_gold_db.py', 'r') as f:
    content = f.read()

# Ganti blok CREATE TABLE dengan sintaks SQL yang valid
old_table_1 = """        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARYKEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            action TEXT,
            qty REAL,
            paxg_price REAL,
            xaut_price REAL,
            gross_spread REAL,
            net_spread REAL,
            cash_impact REAL,
            paxg_balance REAL,
            xaut_balance REAL,
            usdt_balance REAL
        )"""

new_table_1 = """        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            action TEXT,
            qty REAL,
            paxg_price REAL,
            xaut_price REAL,
            gross_spread REAL,
            net_spread REAL,
            cash_impact REAL,
            paxg_balance REAL,
            xaut_balance REAL,
            usdt_balance REAL
        )"""

content = content.replace("id INTEGER PRIMARYKEY AUTOINCREMENT,", "id INTEGER PRIMARY KEY AUTOINCREMENT,")

with open('/home/ubuntu/quantumdex-arbitrage/paper_trade_gold_db.py', 'w') as f:
    f.write(content)

print("File paper_trade_gold_db.py berhasil diperbaiki.")
