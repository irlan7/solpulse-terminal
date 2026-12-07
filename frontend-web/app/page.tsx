"use client";

import React, { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  ArrowRightLeft,
  CheckCircle2,
  ExternalLink,
  Flame,
  Info,
  Layers,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  Wallet,
  Zap,
} from "lucide-react";
import {
  executeVerifiedDevnetTestTx,
  getDevnetWalletBalance,
  PROTOCOL_AUDIT,
  ExecutionResult,
} from "../lib/solanaTx";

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

export default function SolPulseTerminal() {
  const [data, setData] = useState<SolPulseState | null>(null);
  const [loading, setLoading] = useState(true);
  const [walletAddr, setWalletAddr] = useState<string | null>(null);
  const [walletName, setWalletName] = useState<string>("");
  const [devnetBalance, setDevnetBalance] = useState<number | null>(null);
  const [capitalSOL, setCapitalSOL] = useState<string>("0.05");
  const [networkMode, setNetworkMode] = useState<"devnet" | "mainnet-beta">("devnet");
  const [activeTab, setActiveTab] = useState<"arbitrage" | "predict">("arbitrage");
  const [txStatus, setTxStatus] = useState<{
    type: "idle" | "pending" | "success" | "error";
    msg: string;
    result?: ExecutionResult;
  }>({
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
      // ignore transient network errors
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchState();
    const id = setInterval(fetchState, 6000);
    return () => clearInterval(id);
  }, []);

  const refreshWalletBalance = async (pubkey: string) => {
    try {
      const bal = await getDevnetWalletBalance(pubkey);
      setDevnetBalance(bal);
    } catch {
      setDevnetBalance(null);
    }
  };

  const connectWallet = async (preferred: "solflare" | "phantom") => {
    try {
      const w = window as any;
      const provider =
        preferred === "solflare"
          ? w.solflare
          : w.phantom?.solana || w.solana;

      if (!provider) {
        setTxStatus({
          type: "error",
          msg: `WALLET_NOT_FOUND: ${
            preferred === "solflare" ? "Solflare" : "Phantom"
          } extension not detected. Ensure only one Solana wallet extension is active.`,
        });
        return;
      }

      const resp = await provider.connect();
      const pubkey = resp?.publicKey?.toString() || provider.publicKey?.toString();
      if (pubkey) {
        setWalletAddr(pubkey);
        setWalletName(preferred === "solflare" ? "Solflare" : "Phantom");
        setTxStatus({ type: "idle", msg: "" });
        await refreshWalletBalance(pubkey);
      }
    } catch (err: any) {
      setTxStatus({
        type: "error",
        msg: `WALLET_CONNECT_ERROR: ${err?.message || "Wallet connection rejected."}`,
      });
    }
  };

  const executeOneClickHedge = async () => {
    if (!walletAddr) {
      setTxStatus({ type: "error", msg: "WALLET_REQUIRED: Connect Phantom or Solflare first." });
      return;
    }
    setTxStatus({
      type: "pending",
      msg: "Running Devnet pre-flight checks, balance verification, and RPC simulation...",
    });

    try {
      const result = await executeVerifiedDevnetTestTx(capitalSOL, networkMode, walletName);
      await refreshWalletBalance(walletAddr);
      setTxStatus({
        type: "success",
        msg: `Verified Devnet Audit Transaction Confirmed (${result.simulationUnitsConsumed} CU)`,
        result,
      });
    } catch (err: any) {
      setTxStatus({
        type: "error",
        msg: err?.message || "Unknown execution error.",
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
                  DEVNET VERIFIED BUILD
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
                    ? "bg-amber-500/20 text-amber-300"
                    : "text-slate-400 hover:text-white"
                }`}
              >
                Mainnet-Beta (Locked)
              </button>
            </div>

            {walletAddr ? (
              <div className="flex items-center gap-3 rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-2 text-xs font-semibold text-emerald-300">
                <span className="h-2 w-2 rounded-full bg-emerald-400 animate-pulse" />
                <span>{walletName}:</span>
                <span className="font-mono">
                  {walletAddr.slice(0, 4)}...{walletAddr.slice(-4)}
                </span>
                <span className="rounded bg-slate-950/70 px-2 py-0.5 font-mono text-[11px] text-cyan-300">
                  {devnetBalance !== null ? `${devnetBalance.toFixed(4)} DEV SOL` : "Checking SOL..."}
                </span>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <button
                  onClick={() => connectWallet("phantom")}
                  className="flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-purple-500 to-indigo-500 px-3.5 py-2 text-xs font-bold text-white shadow-md transition hover:brightness-110"
                >
                  <Wallet className="h-3.5 w-3.5" />
                  Connect Phantom
                </button>
                <button
                  onClick={() => connectWallet("solflare")}
                  className="flex items-center gap-1.5 rounded-xl border border-amber-500/40 bg-amber-500/10 px-3.5 py-2 text-xs font-semibold text-amber-300 transition hover:bg-amber-500/20"
                >
                  Solflare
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
              <span>Top Spread APR (Simulated Feed)</span>
              <TrendingUp className="h-4 w-4 text-emerald-400" />
            </div>
            <div className="mt-2 text-2xl font-bold text-emerald-400">
              {data?.best_signal ? `${data.best_signal.estimated_apr.toFixed(2)}%` : "157.68%"}
            </div>
            <p className="mt-1 text-xs text-slate-400">
              {data?.best_signal
                ? `Model: Long ${data.best_signal.long_venue} / Short ${data.best_signal.short_venue}`
                : "Model: Long PHOENIX_SPOT / Short DRIFT"}
            </p>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Live RPC Slot (Mainnet Ref)</span>
              <Activity className="h-4 w-4 text-cyan-400" />
            </div>
            <div className="mt-2 font-mono text-2xl font-bold text-white">
              {data?.risk?.solana_slot ? data.risk.solana_slot.toLocaleString() : "Syncing..."}
            </div>
            <p className="mt-1 text-xs text-slate-400">
              LIVE RPC Latency: <span className="text-cyan-300">{data?.risk?.solana_rpc_latency_ms ?? 42} ms</span>
            </p>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Risk & Network Guard</span>
              <ShieldCheck className="h-4 w-4 text-emerald-400" />
            </div>
            <div className="mt-2 flex items-center gap-2 text-xl font-bold text-emerald-300">
              <span>{networkMode === "devnet" ? "DEVNET_SAFE" : "MAINNET_LOCKED"}</span>
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Pre-Flight Simulation: Required
            </p>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/60 p-4">
            <div className="flex items-center justify-between text-xs text-slate-400">
              <span>Protocol Integration Status</span>
              <Layers className="h-4 w-4 text-amber-400" />
            </div>
            <div className="mt-2 text-lg font-bold text-amber-300">
              Devnet Memo + Audit Tx
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Phoenix/Jupiter: Mainnet-Only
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
            Cross-Venue Perps Router & Protocol Audit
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
            PREDICT Spark Event-Driven Hedge (Demo Model)
          </button>
        </div>

        {/* Main Workspace Grid */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
          {/* Left 2 Columns */}
          <div className="space-y-6 lg:col-span-2">
            {activeTab === "arbitrage" ? (
              <div className="rounded-2xl border border-slate-800 bg-slate-900/50 p-6">
                <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="text-base font-bold text-white">
                      Cross-Venue Funding & Basis Scanner (SOL-PERP)
                    </h2>
                    <p className="text-xs text-slate-400">
                      Note: Funding rates & OI below are simulated benchmark snapshots for routing preview
                    </p>
                  </div>
                  <span className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-2.5 py-1 font-mono text-[11px] text-amber-300">
                    {loading ? "Loading..." : "SIMULATED BENCHMARK FEED"}
                  </span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-800 text-slate-400">
                        <th className="pb-3 font-semibold">Venue</th>
                        <th className="pb-3 font-semibold">Chain</th>
                        <th className="pb-3 font-semibold">1h Funding (Sim)</th>
                        <th className="pb-3 font-semibold">Est. APR (Sim)</th>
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
                  PREDICT Spark pm-AMM × Drift Perps Hedge Model (Demo Scenario)
                </div>
                <h2 className="mt-2 text-lg font-bold text-white">
                  {data?.predict_hedge?.market_question ||
                    "SOL ETF Approval / Macro Rate Cut Q4 (PREDICT Spark pm-AMM)"}
                </h2>
                <p className="mt-2 text-xs leading-relaxed text-slate-300">
                  Demonstrates pairing <strong className="text-purple-300">PREDICT Spark pm-AMM</strong> event odds with a{" "}
                  <strong className="text-emerald-300">1x Delta-Neutral SOL-PERP</strong> hedge model. On Devnet, execution submits a verifiable SPL Memo commitment rather than live Mainnet liquidity routing.
                </p>
              </div>
            )}

            {/* Protocol Integration Audit Card */}
            <div className="rounded-2xl border border-slate-800 bg-slate-900/40 p-5">
              <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-300">
                <Info className="h-4 w-4 text-cyan-400" />
                On-Chain Protocol Compatibility Audit (Solana Devnet)
              </div>
              <div className="mt-3 grid grid-cols-1 gap-3 text-xs text-slate-300 sm:grid-cols-3">
                <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
                  <div className="font-bold text-amber-300">1. Phoenix Spot (Mainnet Only)</div>
                  <p className="mt-1 text-[11px] text-slate-400">{PROTOCOL_AUDIT.phoenixSpot.reason}</p>
                </div>
                <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
                  <div className="font-bold text-cyan-300">2. Drift V2 Perps (Devnet PDA Req.)</div>
                  <p className="mt-1 text-[11px] text-slate-400">{PROTOCOL_AUDIT.driftPerps.reason}</p>
                </div>
                <div className="rounded-xl border border-slate-800 bg-slate-950/60 p-3">
                  <div className="font-bold text-emerald-300">3. Active Devnet Execution</div>
                  <p className="mt-1 text-[11px] text-slate-400">
                    Executes a real VersionedTransaction v0 (0.00001 SOL self-commitment + SPL Memo) verified via RPC simulation.
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Right Column: Verified Devnet Execution Box */}
          <div className="rounded-2xl border border-emerald-500/30 bg-slate-900/80 p-6 shadow-xl">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-white">Devnet Verified Execution</h3>
              <span className="rounded-md bg-emerald-500/15 px-2 py-0.5 text-[11px] font-bold text-emerald-300">
                Pre-Flight Simulated
              </span>
            </div>
            <p className="mt-1 text-xs text-slate-400">
              Simulates via Devnet RPC first, then signs & confirms an on-chain SPL Memo routing commitment.
            </p>

            <div className="mt-5 space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-300">
                  Simulated Allocation Size (SOL)
                </label>
                <div className="mt-1.5 flex items-center rounded-xl border border-slate-700 bg-slate-950 px-3.5 py-2.5">
                  <input
                    type="number"
                    step="0.01"
                    min="0.01"
                    max="5"
                    value={capitalSOL}
                    onChange={(e) => setCapitalSOL(e.target.value)}
                    className="w-full bg-transparent font-mono text-base font-bold text-white focus:outline-none"
                  />
                  <span className="text-xs font-bold text-emerald-400">SOL</span>
                </div>
                <div className="mt-1 flex justify-between text-[11px] text-slate-400">
                  <span>Simulated Notional: ${notionalUSD.toFixed(2)}</span>
                  <span>Actual Devnet Cost: ~0.000005 SOL fee</span>
                </div>
              </div>

              <div className="space-y-2 rounded-xl border border-slate-800 bg-slate-950/70 p-3.5 text-xs">
                <div className="flex justify-between">
                  <span className="text-slate-400">On-Chain Instruction 1</span>
                  <span className="font-mono text-white">SystemProgram (0.00001 SOL)</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">On-Chain Instruction 2</span>
                  <span className="font-mono text-emerald-300">SPL Memo Routing Intent</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-400">Target Cluster</span>
                  <span className="font-mono font-semibold text-cyan-300">api.devnet.solana.com</span>
                </div>
              </div>

              <button
                onClick={executeOneClickHedge}
                disabled={txStatus.type === "pending"}
                className="w-full rounded-xl bg-gradient-to-r from-emerald-400 to-cyan-400 py-3.5 text-xs font-extrabold uppercase tracking-wider text-slate-950 shadow-lg shadow-emerald-500/20 transition hover:brightness-110 disabled:opacity-50"
              >
                {txStatus.type === "pending"
                  ? "Simulating & Awaiting Wallet..."
                  : "Simulate & Execute Devnet Audit Tx"}
              </button>

              {txStatus.type !== "idle" && (
                <div
                  className={`rounded-xl border p-3.5 text-xs ${
                    txStatus.type === "success"
                      ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-200"
                      : txStatus.type === "error"
                      ? "border-rose-500/40 bg-rose-500/10 text-rose-200"
                      : "border-cyan-500/40 bg-cyan-500/10 text-cyan-200"
                  }`}
                >
                  <div className="flex items-start gap-2">
                    {txStatus.type === "error" ? (
                      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
                    ) : (
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                    )}
                    <div className="w-full space-y-2 break-words">
                      <p className="font-semibold leading-relaxed">{txStatus.msg}</p>

                      {txStatus.result && (
                        <>
                          <div className="space-y-1 rounded-lg bg-slate-950/80 p-2 font-mono text-[10px] text-slate-300">
                            {txStatus.result.diagnostics.map((d) => (
                              <div key={d.step}>
                                ✓ {d.step}: {d.detail}
                              </div>
                            ))}
                          </div>
                          <a
                            href={`https://explorer.solana.com/tx/${txStatus.result.signature}?cluster=devnet`}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 font-mono text-[11px] font-bold text-emerald-300 underline"
                          >
                            Verify Signature on Solana Explorer (Devnet) <ExternalLink className="h-3 w-3" />
                          </a>
                        </>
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
