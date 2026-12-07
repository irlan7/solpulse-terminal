# SolPulse — Cross-Venue Perps & Prediction Hedge Terminal on Solana

Non-custodial delta-neutral funding rate arbitrage router (Drift Protocol, Jupiter Perps, Phoenix Spot) and PREDICT Spark pm-AMM event-driven perp hedge terminal on Solana.

## Architecture
- **Backend Engine (`backend-arbitrage/`)**: Go real-time funding rate normalizer, Solana RPC slot latency guard (`circuit_breaker.go`), and cross-venue spread scanner.
- **Frontend Terminal (`frontend-web/`)**: Next.js 15 + `@solana/web3.js` non-custodial execution interface supporting Solflare & Phantom wallets.

## Quick Start
1. Run Go Engine: `cd backend-arbitrage && PORT=18095 go run ./cmd/institutional-node`
2. Run Web Terminal: `cd frontend-web && npm install && npm run dev`
