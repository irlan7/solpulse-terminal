package solana

import (
"bytes"
"encoding/json"
"net/http"
"os"
"time"
)

type rpcRequest struct {
JSONRPC string `json:"jsonrpc"`
ID      int    `json:"id"`
Method  string `json:"method"`
}

type rpcSlotResponse struct {
Result uint64 `json:"result"`
}

func GetRPCURL() string {
if u := os.Getenv("SOLANA_RPC_URL"); u != "" {
return u
}
return "https://api.mainnet-beta.solana.com"
}

func FetchLatestSlot() (uint64, int64) {
start := time.Now()
payload, _ := json.Marshal(rpcRequest{
JSONRPC: "2.0",
ID:      1,
Method:  "getSlot",
})

client := &http.Client{Timeout: 3 * time.Second}
resp, err := client.Post(GetRPCURL(), "application/json", bytes.NewBuffer(payload))
latency := time.Since(start).Milliseconds()
if err != nil {
return 0, latency
}
defer resp.Body.Close()

var parsed rpcSlotResponse
if err := json.NewDecoder(resp.Body).Decode(&parsed); err != nil {
return 0, latency
}
return parsed.Result, latency
}

type binanceTicker struct {
Symbol string `json:"symbol"`
Price  string `json:"price"`
}

func FetchSpotPrice(symbol string) float64 {
client := &http.Client{Timeout: 3 * time.Second}
resp, err := client.Get("https://api.binance.com/api/v3/ticker/price?symbol=" + symbol)
if err != nil {
return 0
}
defer resp.Body.Close()

var t binanceTicker
if err := json.NewDecoder(resp.Body).Decode(&t); err != nil {
return 0
}
var p float64
json.Unmarshal([]byte(t.Price), &p)
return p
}
