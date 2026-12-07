package risk

import (
"errors"
"fmt"
"math"
"time"
)

type CircuitBreakerState string

const (
StateNormal        CircuitBreakerState = "NORMAL"
StateSoftHalt      CircuitBreakerState = "SOFT_HALT"
StateHardEmergency CircuitBreakerState = "HARD_EMERGENCY"
)

type RiskTelemetry struct {
State          CircuitBreakerState `json:"state"`
TotalAUMUSD    float64             `json:"total_aum_usd"`
DeltaDriftPct  float64             `json:"delta_drift_pct"`
DrawdownPct    float64             `json:"drawdown_pct"`
SolanaSlot     uint64              `json:"solana_slot"`
SolanaRPCLatMS int64               `json:"solana_rpc_latency_ms"`
Message        string              `json:"message"`
CheckedAt      time.Time           `json:"checked_at"`
}

type PortfolioRiskMonitor struct {
TotalAUMUSD           float64
MaxAllowedDrawdownPct float64
MaxDeltaDriftPct      float64
LastWSSHeartbeat      time.Time
CurrentSolanaSlot     uint64
RPCLatencyMS          int64
CurrentState          CircuitBreakerState
}

func NewRiskMonitor(totalAUM, maxDrawdownPct, maxDeltaPct float64) *PortfolioRiskMonitor {
return &PortfolioRiskMonitor{
TotalAUMUSD:           totalAUM,
MaxAllowedDrawdownPct: maxDrawdownPct,
MaxDeltaDriftPct:      maxDeltaPct,
LastWSSHeartbeat:      time.Now(),
CurrentState:          StateNormal,
}
}

func (rm *PortfolioRiskMonitor) UpdateSolanaTelemetry(slot uint64, latencyMS int64) {
rm.LastWSSHeartbeat = time.Now()
rm.CurrentSolanaSlot = slot
rm.RPCLatencyMS = latencyMS
}

func (rm *PortfolioRiskMonitor) InspectTelemetry(currentNetDeltaUSD, realizedLossUSD float64) (RiskTelemetry, error) {
deltaDriftPct := (math.Abs(currentNetDeltaUSD) / rm.TotalAUMUSD) * 100.0
drawdownPct := (realizedLossUSD / rm.TotalAUMUSD) * 100.0

tel := RiskTelemetry{
State:          StateNormal,
TotalAUMUSD:    rm.TotalAUMUSD,
DeltaDriftPct:  deltaDriftPct,
DrawdownPct:    drawdownPct,
SolanaSlot:     rm.CurrentSolanaSlot,
SolanaRPCLatMS: rm.RPCLatencyMS,
Message:        "Solana RPC & Delta-Neutral Guard Active",
CheckedAt:      time.Now(),
}

if deltaDriftPct > rm.MaxDeltaDriftPct {
rm.CurrentState = StateSoftHalt
tel.State = StateSoftHalt
tel.Message = fmt.Sprintf("CIRCUIT BREAKER: Unhedged Delta %.2f%% > %.2f%%", deltaDriftPct, rm.MaxDeltaDriftPct)
return tel, errors.New(tel.Message)
}

if drawdownPct > rm.MaxAllowedDrawdownPct {
rm.CurrentState = StateHardEmergency
tel.State = StateHardEmergency
tel.Message = "EMERGENCY BREAKER: Drawdown limit breached. TWAP unwind active"
return tel, errors.New(tel.Message)
}

if rm.RPCLatencyMS > 1500 {
rm.CurrentState = StateSoftHalt
tel.State = StateSoftHalt
tel.Message = fmt.Sprintf("CIRCUIT BREAKER: Solana RPC latency %dms > 1500ms", rm.RPCLatencyMS)
return tel, errors.New(tel.Message)
}

rm.CurrentState = StateNormal
return tel, nil
}
