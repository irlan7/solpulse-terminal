package main

import (
"encoding/json"
"log"
"net/http"
"os"
"solpulse-terminal/internal/risk"
"solpulse-terminal/internal/screener"
"solpulse-terminal/internal/solana"
"time"
)

type DashboardPayload struct {
Project     string                     `json:"project"`
Network     string                     `json:"network"`
UpdatedAt   time.Time                  `json:"updated_at"`
Risk        risk.RiskTelemetry         `json:"risk"`
BestSignal  *screener.ArbitrageSignal  `json:"best_signal"`
Snapshots   []screener.MarketSnapshot  `json:"snapshots"`
PredictHedge PredictSparkScenario      `json:"predict_hedge"`
}

type PredictSparkScenario struct {
MarketQuestion   string  `json:"market_question"`
YesProbability   float64 `json:"yes_probability"`
RecommendedHedge string  `json:"recommended_hedge"`
HedgeVenue       string  `json:"hedge_venue"`
EstimatedNetAPR  float64 `json:"estimated_net_apr"`
}

func refreshFeeds(w *screener.MarketWatcher, rm *risk.PortfolioRiskMonitor) {
slot, latency := solana.FetchLatestSlot()
rm.UpdateSolanaTelemetry(slot, latency)

solPrice := solana.FetchSpotPrice("SOLUSDT")
if solPrice == 0 {
solPrice = 185.20
}

// Solana Perps & Spot Orderbook Venues (1h funding interval)
w.UpdateSnapshot("DRIFT", "Solana", "SOL-PERP", 0.00018, 1, 62000000.0, solPrice-0.02, solPrice+0.02)
w.UpdateSnapshot("JUPITER_PERPS", "Solana", "SOL-PERP", 0.00014, 1, 95000000.0, solPrice-0.01, solPrice+0.01)
w.UpdateSnapshot("PHOENIX_SPOT", "Solana", "SOL-PERP", 0.00000, 1, 48000000.0, solPrice-0.01, solPrice+0.01)

// Cross-venue reference benchmarks (8h funding interval)
w.UpdateSnapshot("HYPERLIQUID", "Arbitrum", "SOL-PERP", 0.00011, 1, 54000000.0, solPrice-0.03, solPrice+0.03)
w.UpdateSnapshot("BINANCE", "CEX", "SOL-PERP", 0.00048, 8, 160000000.0, solPrice-0.01, solPrice+0.01)
}

func enableCORS(next http.HandlerFunc) http.HandlerFunc {
return func(w http.ResponseWriter, r *http.Request) {
w.Header().Set("Access-Control-Allow-Origin", "*")
w.Header().Set("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
w.Header().Set("Access-Control-Allow-Headers", "Content-Type")
if r.Method == http.MethodOptions {
w.WriteHeader(http.StatusOK)
return
}
next(w, r)
}
}

func main() {
watcher := screener.NewMarketWatcher()
riskMonitor := risk.NewRiskMonitor(2000000.0, 2.5, 3.5)

refreshFeeds(watcher, riskMonitor)

go func() {
ticker := time.NewTicker(10 * time.Second)
defer ticker.Stop()
for range ticker.C {
refreshFeeds(watcher, riskMonitor)
}
}()

http.HandleFunc("/api/v1/solpulse/state", enableCORS(func(w http.ResponseWriter, r *http.Request) {
tel, _ := riskMonitor.InspectTelemetry(1200.0, 0.0)
sig := watcher.ScanCrossOpportunities("SOL-PERP", 2.0)

resp := DashboardPayload{
Project:    "SolPulse Terminal",
Network:    "Solana Mainnet-Beta",
UpdatedAt:  time.Now(),
Risk:       tel,
BestSignal: sig,
Snapshots:  watcher.GetAllSnapshots(),
PredictHedge: PredictSparkScenario{
MarketQuestion:   "SOL ETF Approval / Macro Rate Cut Q4 (PREDICT Spark pm-AMM)",
YesProbability:   0.68,
RecommendedHedge: "Long Spot SOL (Phoenix) + Short 1x SOL-PERP (Drift)",
HedgeVenue:       "Drift + Phoenix",
EstimatedNetAPR:  157.68,
},
}
w.Header().Set("Content-Type", "application/json")
json.NewEncoder(w).Encode(resp)
}))

port := os.Getenv("PORT")
if port == "" {
port = "8085"
}
log.Printf("SolPulse Go Engine running on :%s", port)
log.Fatal(http.ListenAndServe(":"+port, nil))
}
