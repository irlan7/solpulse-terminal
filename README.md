# SolPulse — Cross-Venue Perps & Prediction Hedge Terminal on Solana

**SolPulse** is a non-custodial delta-neutral funding rate arbitrage router and event-driven perp hedge terminal built for the Solana ecosystem. It pairs a Go real-time telemetry and circuit-breaker backend with a Next.js 15 + `@solana/web3.js` web terminal engineered around strict Devnet network enforcement, pre-flight RPC transaction simulation, and transparent protocol compatibility reporting.

- **Live Terminal:** https://solpulse.quantumpaychain.org
- **Demo Video (YouTube):** https://youtu.be/MEmNbUZMLoU?si=c9J1BIl025Evjy4k
- **Verified Devnet Transaction (Solana Explorer):** https://explorer.solana.com/tx/3WpMtVrfLtwnXPExULjgRXC6W41cMCXVVRoccn9JkvCfDDcwDBvvRdQysAQnmgHYpLXTDKwrkbHhoBG9mfCBjWV9?cluster=devnet
- **Verified Signer / Fee Payer (Devnet):** `G9Eci6HAhD4RyvhK3hPKyGLLBv3XcwzwegzJmsX2ZdgF`

---

## Core Engineering & Safety Highlights

- **Strict Devnet Network & Genesis Guard:** Enforces Solana Devnet (`https://api.devnet.solana.com`) and validates the Devnet genesis hash (`EtWTRABZaYq6iMfeYKouRu166VU2xqa1wcaWoxPkrZBG`) prior to transaction assembly, preventing accidental Mainnet execution during testing and demos.
- **Pre-Flight RPC Simulation & Fresh Blockhash Pipeline:** Queries live wallet SOL balance, compiles a `VersionedTransaction` (`v0`) using pure `TextEncoder` (`Uint8Array`) without browser `Buffer` polyfill pitfalls, runs `connection.simulateTransaction` before invoking the wallet popup, fetches a fresh blockhash right before signing, and surfaces granular error diagnostics rather than masking failures.
- **On-Chain Devnet Audit Commitment:** Executes a verifiable `VersionedTransaction` (`v0`) on Solana Devnet combining a `SystemProgram` transfer commitment and an `SPL Memo` routing payload (`PHOENIX_SPOT_LONG` / `DRIFT_SOL_PERP_1X_SHORT`), confirmed on-chain (`70,677` compute units consumed).
- **RPC Latency & Circuit Breaker Telemetry:** Backend Go engine monitors Solana RPC slot and latency (`circuit_breaker.go`) alongside cross-venue funding spread and `PREDICT Spark` pm-AMM event-hedge scenarios.

---

## Architecture

- **Backend Engine (`backend-arbitrage/`):** Go service (`PORT=18095`) exposing `/api/v1/solpulse/state` with live Solana RPC slot/latency monitoring, circuit-breaker risk state, cross-venue funding spread calculations, and event-hedge scenario modeling.
- **Frontend Terminal (`frontend-web/`):** Next.js 15 (`App Router`) + TypeScript + Tailwind CSS + `@solana/web3.js` non-custodial terminal supporting Phantom and Solflare wallets, step-by-step execution diagnostics, and direct Solana Explorer verification links.

---

## Network & Protocol Compatibility Audit (Transparent Status)

To maintain technical accuracy for judges and evaluators, SolPulse explicitly separates verified Devnet execution from benchmark feeds and Mainnet-only liquidity venues:

| Component / Protocol | Program / Endpoint Reference | Current Status | Technical Notes |
| :--- | :--- | :--- | :--- |
| **Solana Devnet Execution** | `https://api.devnet.solana.com` + `MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr` | **Verified On-Chain (Devnet)** | `VersionedTransaction` (`v0`) simulated, signed, broadcast, and confirmed on Devnet. |
| **Solana RPC Slot & Latency** | Go Engine RPC Monitor (`circuit_breaker.go`) | **Live Telemetry** | Live RPC slot and round-trip latency queried from Solana RPC. |
| **Cross-Venue Funding & PREDICT Feed** | `/api/v1/solpulse/state` | **Simulated Benchmark Feed** | Funding rates, APRs, open interest, and event-hedge probabilities use structured benchmark snapshots for routing preview. |
| **Phoenix Spot** | `PhoeNiXZ8ByJGLkxNfZRnkUfjvmuYqLR89jjFHGqdXY` | **Mainnet-Beta Only (Mocked Leg)** | Phoenix V1 orderbook liquidity is deployed on Mainnet-Beta; no active SOL/USDC Devnet market is wired for atomic swaps. |
| **Drift Protocol Perps** | `dRiftyHA39MWEi3m9aunc5MzRF1JYuBsbn6VPcn33UH` | **Devnet PDA / Mainnet Target** | Drift V2 program exists on Devnet but requires initialized `UserStats`/`User` PDAs and pull-oracle updates for live order placement. |
| **Jupiter Aggregator** | `JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5QNyVTaV4` | **Mainnet-Beta Only** | Jupiter swap routing targets Mainnet-Beta liquidity pools. |

---

## Quick Start

### 1. Run Go Engine
```bash
cd backend-arbitrage
PORT=18095 go run ./cmd/institutional-node
cd frontend-web
npm install
npm run build
npm run start -- -p 13095
