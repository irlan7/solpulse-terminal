// =====================================================================
// 🕯️ candleAggregator — murni logic matematis mengubah aliran trade
// menjadi candle OHLC per-menit. TIDAK ADA React, TIDAK ADA UI di sini,
// supaya bisa di-unit-test terpisah dan dipakai ulang di komponen lain
// (misal mini-chart di halaman lain) tanpa duplikasi logic.
// =====================================================================

export type Candle = {
  x: number; // timestamp awal menit (unix millis)
  y: [number, number, number, number]; // [open, high, low, close]
};

export class CandleAggregator {
  private candles: Candle[] = [];
  private maxCandles: number;

  constructor(maxCandles: number = 100) {
    this.maxCandles = maxCandles;
  }

  /** Masukkan satu trade baru, kembalikan array candle TERBARU (immutable-style). */
  addTrade(price: number, timestamp: number): Candle[] {
    const timeBucket = Math.floor(timestamp / 60000) * 60000;
    const last = this.candles[this.candles.length - 1];

    if (!last || last.x !== timeBucket) {
      // Menit baru -> candle baru
      this.candles.push({ x: timeBucket, y: [price, price, price, price] });
      if (this.candles.length > this.maxCandles) {
        this.candles.shift();
      }
    } else {
      // Masih menit yang sama -> update candle berjalan
      const [open, high, low] = last.y;
      last.y = [open, Math.max(high, price), Math.min(low, price), price];
    }

    return [...this.candles];
  }

  getCandles(): Candle[] {
    return [...this.candles];
  }

  /** Inisialisasi dari data historis (misal hasil fetch REST candle awal). */
  seed(initialCandles: Candle[]) {
    this.candles = [...initialCandles].slice(-this.maxCandles);
  }
}
