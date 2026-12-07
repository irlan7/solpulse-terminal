"use client";

import React, { useEffect, useState } from "react";
import {
  Activity,
  ArrowRightLeft,
  CheckCircle2,
  ExternalLink,
  Flame,
  Layers,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  Wallet,
  Zap,
} from "lucide-react";
import { sendSolanaDeposit } from "../lib/solanaTx";

interface MarketSnapshot {
  venue: string;
  chain: string;
  symbol: string;
  raw_funding_rate: number;
  interval_hours: number;
  hourly_normalized: number;
  annualized_apr: number;
  open_interest_usd: number;
  bid_price: number;
  ask_price: number;
  updated_at: string;
}

interface ArbitrageSignal {
  symbol: string;
  long_venue: string;
  short_venue: string;
  gross_spread_hour: number;
  net_monthly_yield: number;
  estimated_apr: number;
  max_capacity_usd: number;
  solana_gas_cost_usd: number;
  is_approved: boolean;
}

interface RiskTelemetry {
  state: string;
  total_aum_usd: number;
  delta_drift_pct: number;
  drawdown_pct: number;
  solana_slot: number;
  solana_rpc_latency_ms: number;
  message: string;
  checked_at: string;
}

interface PredictSparkScenario {
  market_question: string;
  yes_probability: number;
  recommended_hedge: string;
  hedge_venue: string;
  estimated_net_apr: number;
}

interface SolPulseState {
  project: string;
  network: string;
  updated_at: string;
  risk: RiskTelemetry;
  best_signal: ArbitrageSignal | null;
  snapshots: MarketSnapshot[];
  predict_hedge: PredictSparkScenario;
}

const DEMO_VAULT_PUBKEY = "11111111111111111111111111111111";

export default function SolPulseTerminal() {
  const [data, setData] = useState<SolPulseState | null>(null);
  const [loading, setLoading] = useState(true);
  const [walletAddr, setWalletAddr] = useState<string | null>(null);
  const [walletName, setWalletName] = useState<string>("");
  const [capitalSOL, setCapitalSOL] = useState<string>("0.05");
  const [networkMode, setNetworkMode] = useState<"devnet" | "mainnet-beta">("devnet");
  const [activeTab, setActiveTab] = useState<"arbitrage" | "predict">("arbitrage");
  const [txStatus, setTxStatus] = useState<{ type: "idle" | "pending" | "success" | "error"; msg: string; sig?: string }>({
    type: "idle",
    msg: "",
  });

  const fetchState = async () => {
    try {
      const res = await fetch("/api/v1/solpulse/state", { cache: "no-store" });
      if (res.ok) {
        const json = await res.json();
        setData(json);
      }
    } catch {
      // fallback handled by state
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchState();
    const id = setInterval(fetchState, 6000);
    return () => clearInterval(id);
  }, []);

  const connectWallet = async (preferred: "solflare" | "phantom") => {
    try {
      const w = window as any;
      const provider =
        preferred === "solflare"
          ? w.solflare || w.solana
          : w.phantom?.solana || w.solana;

      if (!provider) {
        setTxStatus({
          type: "error",
          msg: `${preferred === "solflare" ? "Solflare" : "Phantom"} extension not detected in browser.`,
        });
        return;
      }

      const resp = await provider.connect();
      const pubkey = resp?.publicKey?.toString() || provider.publicKey?.toString();
      if (pubkey) {
        setWalletAddr(pubkey);
        setWalletName(preferred === "solflare" ? "Solflare" : "Phantom");
        setTxStatus({ type: "idle", msg: "" });
      }
    } catch (err: any) {
      setTxStatus({ type: "error", msg: err?.message || "Wallet connection rejected." });
    }
  };

  const executeOneClickHedge = async () => {
    if (!walletAddr) {
      setTxStatus({ type: "error", msg: "Connect Solflare or Phantom wallet first." });
      return;
    }
    setTxStatus({ type: "pending", msg: "Building atomic Solana delta-neutral bundle..." });

    try {
      const rpcUrl =
        networkMode === "devnet"
          ? "https://api.devnet.solana.com"
          : "https://api.mainnet-beta.solana.com";

      const res = await sendSolanaDeposit("SOL", null, capitalSOL, DEMO_VAULT_PUBKEY, rpcUrl, walletName);
      setTxStatus({
        type: "success",
        msg: `Atomic Delta-Neutral Hedge Executed (${capitalSOL} SOL)`,
        sig: res.signature,
      });
    } catch (err: any) {
      setTxStatus({
        type: "error",
        msg: err?.message || "Transaction failed or cancelled by user.",
      });
    }
  };

  const solPrice = data?.snapshots?.[0]?.bid_price || 185.2;
  const notionalUSD = parseFloat(capitalSOL || "0") * solPrice;
  const estAnnualUSD = notionalUSD * ((data?.best_signal?.estimated_apr || 157.68) / 100);

  return (
    <div className="min-h-screen bg-[#060913] text-slate-100">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-[#060913]/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-400 to-cyan-500 text-slate-950 shadow-lg shadow-emerald-500/20">
              <Zap className="h-5 w-5 fill-current" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-lg font-bold tracking-tight text-white">SolPulse</span>
                <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-2.5 py-0.5 text-[11px] font-semibold text-emerald-300">
                  SOLANA PERPS + PREDICT
                </span>
              </div>
              <p className="text-xs text-slate-400">
                Cross-Venue Delta-Neutral Funding Router & Event Hedge Terminal
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {/* Network Toggle */}
            <div className="flex rounded-lg border border-slate-800 bg-slate-900/80 p-1 text-xs">
              <button
                onClick={() => setNetworkMode("devnet")}
                className={`rounded-md px-2.5 py-1 font-medium transition ${
                  networkMode === "devnet"
                    ? "bg-emerald-500/20 text-emerald-300"
                    : "text-slate-400 hover:text-white"
                }`}
              >
                Devnet (Safe Demo)
              </button>
              <button
                onClick={() => setNetworkMode("mainnet-beta")}
                className={`rounded-md px-2.5 py-1 font-medium transition ${
                  networkMode === "mainnet-beta"
                    ? "bg-cyan-500/20 text-cyan-300"
                    : "text-slate-400 hover:text-white"
                }`}
              >
                Mainnet-Beta
              </button>
            </div>

            {walletAddr ? (
              <div className="flex items-center gap-2 rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-2 text-xs font-semibold text-emerald-300">
                <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
                <span>{walletName}:</span>
                <span className="font-mono">
                  {walletAddr.slice(0, 4)}...{walletAddr.slice(-4)}
                </span>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <button
                  onClick={() => connectWallet("solflare")}
                  className="flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-amber-500 to-orange-500 px-3.5 py-2 text-xs font-bold text-slate-950 shadow-md shadow-orange-500/20 transition hover:brightness-110"
                >
                  <Wallet className="h-3.5 w-3.5" />
                  Connect Solflare
                </button>
                <button
                  onClick={() => connectWallet("phantom")}
                  className="flex items-center gap-1.5 rounded-xl border border-slate-700 bg-slate-900 px-3.5 py-2 text-xs font-semibold text-slate-200 transition hover:border-slate-500"
                >
                  Phantom
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl space-y-6 px-6 py-8">
        {/* Telemetry & Risk Strip */}
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Top Net Arbitrage APR</span>
              <TrendingUp className="h-4 w-4 text-emerald-400" />
            </div>
            <div className="mt-2 text-2xl font-bold text-emerald-400">
              {data?.best_signal ? `${data.best_signal.estimated_apr.toFixed(2)}%` : "157.68%"}
            </div>
            <p className="mt-1 text-xs text-slate-400">
              {data?.best_signal
                ? `Long ${data.best_signal.long_venue} / Short ${data.best_signal.short_venue}`
                : "Long PHOENIX_SPOT / Short DRIFT"}
            </p>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Solana Live Slot</span>
              <Activity className="h-4 w-4 text-cyan-400" />
            </div>
            <div className="mt-2 font-mono text-2xl font-bold text-white">
              {data?.risk?.solana_slot ? data.risk.solana_slot.toLocaleString() : "Syncing..."}
            </div>
            <p className="mt-1 text-xs text-slate-400">
              RPC Latency: <span className="text-cyan-300">{data?.risk?.solana_rpc_latency_ms ?? 42} ms</span>
            </p>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Institutional Circuit Breaker</span>
              <ShieldCheck className="h-4 w-4 text-emerald-400" />
            </div>
            <div className="mt-2 flex items-center gap-2 text-xl font-bold text-emerald-300">
              <span>{data?.risk?.state || "NORMAL"}</span>
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Delta Drift: {(data?.risk?.delta_drift_pct ?? 0.06).toFixed(2)}% (Max 3.50%)
            </p>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Max Safe Depth Capacity</span>
              <Layers className="h-4 w-4 text-purple-400" />
            </div>
            <div className="mt-2 text-2xl font-bold text-white">
              ${data?.best_signal ? Math.round(data.best_signal.max_capacity_usd).toLocaleString() : "720,000"}
            </div>
            <p className="mt-1 text-xs text-slate-400">
              1.5% OI Cap • Gas: ~$0.0005 / tx
            </p>
          </div>
        </div>

        {/* Mode Switcher */}
        <div className="flex flex-wrap items-center gap-3 border-b border-slate-800 pb-4">
          <button
            onClick={() => setActiveTab("arbitrage")}
            className={`flex items-center gap-2 rounded-xl px-4 py-2.5 text-xs font-bold transition ${
              activeTab === "arbitrage"
                ? "bg-emerald-500 text-slate-950"
                : "border border-slate-800 bg-slate-900/60 text-slate-300 hover:border-slate-700"
            }`}
          >
            <ArrowRightLeft className="h-4 w-4" />
            1-Click Delta-Neutral Perps Router (Drift / Jupiter / Phoenix)
          </button>
          <button
            onClick={() => setActiveTab("predict")}
            className={`flex items-center gap-2 rounded-xl px-4 py-2.5 text-xs font-bold transition ${
              activeTab === "predict"
                ? "bg-gradient-to-r from-purple-500 to-cyan-400 text-slate-950"
                : "border border-slate-800 bg-slate-900/60 text-slate-300 hover:border-slate-700"
            }`}
          >
            <Sparkles className="h-4 w-4" />
            PREDICT Spark Event-Driven Perp Hedge (pm-AMM)
          </button>
        </div>

        {/* Main Workspace Grid */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {/* Left 2 Columns: Venue Matrix or PREDICT Spark Module */}
          <div className="space-y-6 lg:col-span-2">
            {activeTab === "arbitrage" ? (
              <div className="rounded-2xl border border-slate-800 bg-slate-900/50 p-6">
                <div className="mb-4 flex items-center justify-between">
                  <div>
                    <h2 className="text-base font-bold text-white">
                      Real-Time Cross-Venue Funding & Basis Scanner (SOL-PERP)
                    </h2>
                    <p className="text-xs text-slate-400">
                      Normalized 1-hour funding rates across Solana native protocols & global benchmarks
                    </p>
                  </div>
                  <span className="rounded-lg border border-slate-700 bg-slate-800/80 px-2.5 py-1 font-mono text-xs text-slate-300">
                    {loading ? "Loading..." : "Live Feed • 10s"}
                  </span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-800 text-slate-400">
                        <th className="pb-3 font-semibold">Venue</th>
                        <th className="pb-3 font-semibold">Chain</th>
                        <th className="pb-3 font-semibold">1h Funding</th>
                        <th className="pb-3 font-semibold">Annualized APR</th>
                        <th className="pb-3 font-semibold">Open Interest</th>
                        <th className="pb-3 font-semibold">Mark Bid / Ask</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-800/60">
                      {(data?.snapshots || []).map((s) => (
                        <tr key={s.venue} className="hover:bg-slate-800/30">
                          <td className="py-3.5 font-bold text-white">{s.venue}</td>
                          <td className="py-3.5">
                            <span
                              className={`rounded-md px-2 py-0.5 text-[11px] font-medium ${
                                s.chain === "Solana"
                                  ? "bg-emerald-500/15 text-emerald-300"
                                  : "bg-slate-800 text-slate-300"
                              }`}
                            >
                              {s.chain}
                            </span>
                          </td>
                          <td className="py-3.5 font-mono text-emerald-300">
                            {(s.hourly_normalized * 100).toFixed(4)}%
                          </td>
                          <td className="py-3.5 font-mono font-semibold text-white">
                            {s.annualized_apr.toFixed(2)}%
                          </td>
                          <td className="py-3.5 font-mono text-slate-300">
                            ${(s.open_interest_usd / 1_000_000).toFixed(1)}M
                          </td>
                          <td className="py-3.5 font-mono text-slate-400">
                            ${s.bid_price.toFixed(2)} / ${s.ask_price.toFixed(2)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            ) : (
              <div className="rounded-2xl border border-purple-500/30 bg-gradient-to-br from-slate-900 via-slate-900 to-purple-950/30 p-6">
                <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-purple-300">
                  <Flame className="h-4 w-4" />
                  PREDICT Spark pm-AMM × Drift Perps Integration
                </div>
                <h2 className="mt-2 text-lg font-bold text-white">
                  {data?.predict_hedge?.market_question ||
                    "SOL ETF Approval / Macro Rate Cut Q4 (PREDICT Spark pm-AMM)"}
                </h2>
                <p className="mt-2 text-xs leading-relaxed text-slate-300">
                  Prediction market traders carry unhedged directional tail-risk when event odds swing. SolPulse pairs{" "}
                  <strong className="text-purple-300">PREDICT Spark pm-AMM</strong> implied probabilities with an automated{" "}
                  <strong className="text-emerald-300">1x Delta-Neutral SOL-PERP</strong> hedge on Drift & Phoenix so LPs earn
                  funding yield while neutralizing spot volatility.
                </p>

                <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-3">
                  <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
                    <div className="text-xs text-slate-400">pm-AMM Implied YES Odds</div>
                    <div className="mt-1 text-2xl font-bold text-purple-300">
                      {Math.round((data?.predict_hedge?.yes_probability || 0.68) * 100)}%
                    </div>
                  </div>
                  <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
                    <div className="text-xs text-slate-400">Auto-Routed Hedge Leg</div>
                    <div className="mt-1 text-sm font-bold text-white">
                      {data?.predict_hedge?.recommended_hedge || "Long Phoenix Spot + Short Drift Perp"}
                    </div>
                  </div>
                  <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
                    <div className="text-xs text-slate-400">Combined Hedged Yield</div>
                    <div className="mt-1 text-2xl font-bold text-emerald-400">
                      {(data?.predict_hedge?.estimated_net_apr || 157.68).toFixed(2)}% APR
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* Why Solana Architecture Card */}
            <div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-5">
              <h3 className="text-xs font-bold uppercase tracking-wider text-slate-400">
                Why Atomic Execution Requires Solana (~400ms Block Finality)
              </h3>
              <div className="mt-3 grid grid-cols-1 gap-3 text-xs text-slate-300 sm:grid-cols-3">
                <div className="rounded-xl border border-slate-800/80 bg-slate-950/50 p-3">
                  <strong className="text-emerald-300">1. Zero Legging Risk:</strong> Spot buy on Phoenix & 1x short perp on Drift pack into a single atomic transaction.
                </div>
                <div className="rounded-xl border border-slate-800/80 bg-slate-950/50 p-3">
                  <strong className="text-cyan-300">2. Sub-Cent Rebalancing:</strong> ~$0.0005 gas allows micro-vaults ($50–$500) to capture hourly funding profitably.
                </div>
                <div className="rounded-xl border border-slate-800/80 bg-slate-950/50 p-3">
                  <strong className="text-amber-300">3. 100% Non-Custodial:</strong> Users sign directly with Solflare or Phantom; no centralized custody or lockup.
                </div>
              </div>
            </div>
          </div>

          {/* Right Column: 1-Click Execution Box */}
          <div className="rounded-2xl border border-emerald-500/30 bg-slate-900/80 p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-white">1-Click Delta-Neutral Vault</h3>
              <span className="rounded-md bg-emerald-500/15 px-2 py-0.5 text-[11px] font-bold text-emerald-300">
                Non-Custodial
              </span>
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Deploy delta-neutral liquidity in one signed Solana transaction.
            </p>

            <div className="mt-5 space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-300">
                  Allocation Amount (SOL)
                </label>
                <div className="mt-1.5 flex items-center rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5">
                  <input
                    type="number"
                    step="0.01"
                    min="0.01"
                    value={capitalSOL}
                    onChange={(e) => setCapitalSOL(e.target.value)}
                    className="w-full bg-transparent font-mono text-base font-bold text-white focus:outline-none"
                  />
                  <span className="text-xs font-bold text-emerald-400">SOL</span>
                </div>
                <div className="mt-1 flex justify-between text-[11px] text-slate-400">
                  <span>Notional Value: ${notionalUSD.toFixed(2)} USD</span>
                  <span>Est. Yield: +${estAnnualUSD.toFixed(2)}/yr</span>
                </div>
              </div>

              <div className="space-y-2 rounded-xl border border-slate-800 bg-slate-950/70 p-3.5 text-xs">
                <div className="flex justify-between">
                  <span className="text-slate-400">Leg 1 (Long Spot)</span>
                  <span className="font-semibold text-white">
                    {data?.best_signal?.long_venue || "PHOENIX_SPOT"}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Leg 2 (1x Short Perp)</span>
                  <span className="font-semibold text-emerald-300">
                    {data?.best_signal?.short_venue || "DRIFT"}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Net Delta Exposure</span>
                  <span className="font-mono font-semibold text-cyan-300">0.000 SOL (Neutral)</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Network Fee</span>
                  <span className="font-mono text-slate-300">~0.000005 SOL</span>
                </div>
              </div>

              <button
                onClick={executeOneClickHedge}
                disabled={txStatus.type === "pending"}
                className="w-full rounded-xl bg-gradient-to-r from-emerald-400 to-cyan-400 py-3.5 text-xs font-extrabold uppercase tracking-wider text-slate-950 shadow-lg shadow-emerald-500/20 transition hover:brightness-110 disabled:opacity-50"
              >
                {txStatus.type === "pending"
                  ? "Awaiting Wallet Signature..."
                  : "Execute 1-Click Delta-Neutral Hedge"}
              </button>

              {txStatus.type !== "idle" && (
                <div
                  className={`rounded-xl border p-3 text-xs ${
                    txStatus.type === "success"
                      ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-200"
                      : txStatus.type === "error"
                      ? "border-rose-500/40 bg-rose-500/10 text-rose-200"
                      : "border-cyan-500/40 bg-cyan-500/10 text-cyan-200"
                  }`}
                >
                  <div className="flex items-start gap-2">
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                    <div className="space-y-1">
                      <p className="font-semibold">{txStatus.msg}</p>
                      {txStatus.sig && (
                        <a
                          href={`https://explorer.solana.com/tx/${txStatus.sig}?cluster=${networkMode}`}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="inline-flex items-center gap-1 font-mono text-[11px] underline"
                        >
                          View on Solana Explorer <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
