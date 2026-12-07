import requests

def scan_funding_rates(min_rate=0.0001, min_volume_usdt=500000):
    url = "https://contract.mexc.com/api/v1/contract/detail"
    try:
        res = requests.get(url, timeout=10)
        data = res.json()
        if not data.get("success"):
            print("Gagal mengambil data dari API MEXC:", data)
            return

        contracts = data.get("data", [])
        candidates = []

        for c in contracts:
            symbol = c.get("symbol", "")
            
            # Parsing funding rate (handling float / string)
            raw_rate = c.get("fundingRate")
            if raw_rate is None:
                continue
            try:
                funding_rate = float(raw_rate)
            except (ValueError, TypeError):
                continue

            # Parsing volume (cek berbagai variasi key dari API MEXC)
            last_price = float(c.get("lastPrice", 0) or 0)
            vol_contracts = float(c.get("volume24", 0) or 0)
            vol_amount = float(c.get("amount24", 0) or 0)

            # Jika amount24 sudah berupa USDT, pakai langsung; jika tidak, kalikan volume * harga
            vol_usdt = vol_amount if vol_amount > 0 else (vol_contracts * last_price)

            # Filter: pasangan USDT, funding rate positif, dan lolos volume minimal
            if symbol.endswith("_USDT") and funding_rate >= min_rate and vol_usdt >= min_volume_usdt:
                daily_yield = funding_rate * 3 * 100
                candidates.append({
                    "symbol": symbol,
                    "funding_rate_pct": funding_rate * 100,
                    "daily_yield_pct": daily_yield,
                    "volume_usdt": vol_usdt
                })

        candidates.sort(key=lambda x: x["funding_rate_pct"], reverse=True)

        print("\n" + "="*70)
        print(f"{'PASANGAN':<16} | {'RATE / SESI':<12} | {'EST. HARIAN':<12} | {'VOLUME 24H (USDT)':<18}")
        print("="*70)
        
        if not candidates:
            print("Tidak ada pasangan yang memenuhi kriteria filter saat ini.")
            print("Tips: Jalankan dengan min_rate lebih rendah atau cek apakah market sedang sideways.")
        else:
            for cand in candidates[:15]:
                print(f"{cand['symbol']:<16} | {cand['funding_rate_pct']:>9.4f}% | {cand['daily_yield_pct']:>9.4f}% | ${cand['volume_usdt']:>15,.0f}")
        print("="*70)

    except Exception as e:
        print(f"Terjadi error saat scan: {e}")

if __name__ == "__main__":
    scan_funding_rates()
