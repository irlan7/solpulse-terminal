package screener

import (
"fmt"
"math"
"sync"
"time"
)

type MarketSnapshot struct {
Venue            string    `json:"venue"`
Chain            string    `json:"chain"`
Symbol           string    `json:"symbol"`
RawFundingRate   float64   `json:"raw_funding_rate"`
IntervalHours    int       `json:"interval_hours"`
HourlyNormalized float64   `json:"hourly_normalized"`
AnnualizedAPR    float64   `json:"annualized_apr"`
OpenInterestUSD  float64   `json:"open_interest_usd"`
BidPrice         float64   `json:"bid_price"`
AskPrice         float64   `json:"ask_price"`
UpdatedAt        time.Time `json:"updated_at"`
}

type ArbitrageSignal struct {
Symbol           string  `json:"symbol"`
LongVenue        string  `json:"long_venue"`
ShortVenue       string  `json:"short_venue"`
GrossSpreadHour  float64 `json:"gross_spread_hour"`
NetMonthlyYield  float64 `json:"net_monthly_yield"`
EstimatedAPR     float64 `json:"estimated_apr"`
MaxCapacityUSD   float64 `json:"max_capacity_usd"`
SolanaGasCostUSD float64 `json:"solana_gas_cost_usd"`
IsApproved       bool    `json:"is_approved"`
}

type MarketWatcher struct {
mu        sync.RWMutex
snapshots map[string]MarketSnapshot
}

func NewMarketWatcher() *MarketWatcher {
return &MarketWatcher{
snapshots: make(map[string]MarketSnapshot),
}
}

func (w *MarketWatcher) UpdateSnapshot(venue, chain, symbol string, rawRate float64, interval int, oi, bid, ask float64) {
w.mu.Lock()
defer w.mu.Unlock()

hourly := rawRate / float64(interval)
apr := hourly * 8760.0 * 100.0

key := fmt.Sprintf("%s:%s", venue, symbol)
w.snapshots[key] = MarketSnapshot{
Venue:            venue,
Chain:            chain,
Symbol:           symbol,
RawFundingRate:   rawRate,
IntervalHours:    interval,
HourlyNormalized: hourly,
AnnualizedAPR:    apr,
OpenInterestUSD:  oi,
BidPrice:         bid,
AskPrice:         ask,
UpdatedAt:        time.Now(),
}
}

func (w *MarketWatcher) GetAllSnapshots() []MarketSnapshot {
w.mu.RLock()
defer w.mu.RUnlock()

list := make([]MarketSnapshot, 0, len(w.snapshots))
for _, snap := range w.snapshots {
list = append(list, snap)
}
return list
}

func (w *MarketWatcher) ScanCrossOpportunities(symbol string, minMonthlyPct float64) *ArbitrageSignal {
w.mu.RLock()
defer w.mu.RUnlock()

venues := []string{"DRIFT", "JUPITER_PERPS", "PHOENIX_SPOT", "HYPERLIQUID", "BINANCE"}
var bestSignal *ArbitrageSignal
highestNet := -999.0

for _, longV := range venues {
for _, shortV := range venues {
if longV == shortV {
continue
}

snapLong, okL := w.snapshots[fmt.Sprintf("%s:%s", longV, symbol)]
snapShort, okS := w.snapshots[fmt.Sprintf("%s:%s", shortV, symbol)]
if !okL || !okS {
continue
}

grossSpreadHour := snapShort.HourlyNormalized - snapLong.HourlyNormalized
grossMonthly := grossSpreadHour * 24.0 * 30.0 * 100.0
netMonthly := grossMonthly - 0.045

minOI := math.Min(snapLong.OpenInterestUSD, snapShort.OpenInterestUSD)
maxSafeCapital := minOI * 0.015

if netMonthly > highestNet && netMonthly >= minMonthlyPct {
highestNet = netMonthly
bestSignal = &ArbitrageSignal{
Symbol:           symbol,
LongVenue:        longV,
ShortVenue:       shortV,
GrossSpreadHour:  grossSpreadHour,
NetMonthlyYield:  netMonthly,
EstimatedAPR:     grossSpreadHour * 8760.0 * 100.0,
MaxCapacityUSD:   maxSafeCapital,
SolanaGasCostUSD: 0.0005,
IsApproved:       true,
}
}
}
}

return bestSignal
}
