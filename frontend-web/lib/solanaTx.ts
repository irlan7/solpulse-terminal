import {
  Connection,
  PublicKey,
  SystemProgram,
  TransactionInstruction,
  TransactionMessage,
  VersionedTransaction,
  LAMPORTS_PER_SOL,
} from "@solana/web3.js";

export const SOLANA_DEVNET_RPC = "https://api.devnet.solana.com";
export const DEVNET_GENESIS_HASH = "EtWTRABZaYq6iMfeYKouRu166VU2xqa1wcaWoxPkrZBG";
export const MEMO_PROGRAM_ID = new PublicKey("MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr");

export const PROTOCOL_AUDIT = {
  phoenixSpot: {
    programId: "PhoeNiXZ8ByJGLkxNfZRnkUfjvmuYqLR89jjFHGqdXY",
    devnetSupported: false,
    reason: "Phoenix V1 orderbook markets are deployed on Mainnet-Beta; no active SOL/USDC Devnet market.",
  },
  driftPerps: {
    programId: "dRiftyHA39MWEi3m9aunc5MzRF1JYuBsbn6VPcn33UH",
    devnetSupported: true,
    reason: "Drift V2 exists on Devnet, but requires initialized UserStats + User PDA accounts and Pyth Devnet pull-oracle updates.",
  },
  jupiterRouter: {
    programId: "JUP6LkbZbjS1jKKwapdHNy74zcZ3tLUZoi5QNyVTaV4",
    devnetSupported: false,
    reason: "Jupiter V6 Quote/Swap API routes Mainnet-Beta liquidity pools only.",
  },
};

export interface DiagnosticLog {
  step: string;
  status: "ok" | "warn" | "error";
  detail: string;
}

export interface ExecutionResult {
  signature: string;
  userAddress: string;
  network: "devnet";
  balanceBeforeSOL: number;
  simulationUnitsConsumed: number;
  simulationLogs: string[];
  diagnostics: DiagnosticLog[];
}

export async function getDevnetWalletBalance(
  publicKeyStr: string,
  rpcUrl: string = SOLANA_DEVNET_RPC
): Promise<number> {
  const connection = new Connection(rpcUrl, "confirmed");
  const pubkey = new PublicKey(publicKeyStr);
  const lamports = await connection.getBalance(pubkey, "confirmed");
  return lamports / LAMPORTS_PER_SOL;
}

function buildMemoInstruction(userPublicKey: PublicKey, amountSOL: number): TransactionInstruction {
  const memoPayload = JSON.stringify({
    app: "SolPulse",
    mode: "DEVNET_AUDIT_COMMITMENT",
    allocation_sol: amountSOL,
    simulated_legs: ["PHOENIX_SPOT_LONG", "DRIFT_SOL_PERP_1X_SHORT"],
    ts: Date.now(),
  });
  const memoBytes = new TextEncoder().encode(memoPayload);
  return new TransactionInstruction({
    keys: [{ pubkey: userPublicKey, isSigner: true, isWritable: false }],
    programId: MEMO_PROGRAM_ID,
    data: memoBytes as any,
  });
}

export async function executeVerifiedDevnetTestTx(
  amountStr: string,
  networkMode: "devnet" | "mainnet-beta",
  preferredWallet?: string
): Promise<ExecutionResult> {
  const diagnostics: DiagnosticLog[] = [];

  if (networkMode !== "devnet") {
    throw new Error(
      "MAINNET_BLOCKED: Execution is locked to Solana Devnet for safety. Switch network toggle to 'Devnet (Safe Demo)'."
    );
  }
  diagnostics.push({
    step: "1. Network Policy",
    status: "ok",
    detail: "Enforced Solana Devnet exclusively.",
  });

  const w = window as any;
  const provider =
    typeof window !== "undefined"
      ? preferredWallet?.toLowerCase() === "solflare"
        ? w.solflare
        : w.phantom?.solana || w.solana
      : null;

  if (!provider) {
    throw new Error("WALLET_NOT_FOUND: Phantom or Solflare extension not injected in window.");
  }

  if (!provider.isConnected || !provider.publicKey) {
    await provider.connect();
  }

  const userPublicKey = new PublicKey(provider.publicKey.toString());
  diagnostics.push({
    step: "2. Wallet Connected",
    status: "ok",
    detail: `Fee payer verified: ${userPublicKey.toBase58()}`,
  });

  const connection = new Connection(SOLANA_DEVNET_RPC, "confirmed");
  const genesisHash = await connection.getGenesisHash();
  if (genesisHash !== DEVNET_GENESIS_HASH) {
    throw new Error(`WRONG_RPC_CLUSTER: Expected Devnet genesis (${DEVNET_GENESIS_HASH}), got ${genesisHash}.`);
  }
  diagnostics.push({
    step: "3. RPC Genesis Verified",
    status: "ok",
    detail: `Connected to Solana Devnet (${genesisHash.slice(0, 12)}...)`,
  });

  const parsedAmount = parseFloat(amountStr);
  if (isNaN(parsedAmount) || parsedAmount <= 0 || parsedAmount > 5) {
    throw new Error(`INVALID_SIZE: Allocation '${amountStr}' SOL out of safe Devnet test bounds (0.001 - 5.0 SOL).`);
  }

  const lamportsBalance = await connection.getBalance(userPublicKey, "confirmed");
  const balanceSOL = lamportsBalance / LAMPORTS_PER_SOL;
  const testTransferLamports = 10_000;
  const minRequiredLamports = testTransferLamports + 15_000;

  if (lamportsBalance < minRequiredLamports) {
    throw new Error(
      `INSUFFICIENT_DEVNET_SOL: Wallet ${userPublicKey.toBase58()} has ${balanceSOL.toFixed(6)} SOL on Devnet.`
    );
  }
  diagnostics.push({
    step: "4. Devnet Balance Verified",
    status: "ok",
    detail: `Available: ${balanceSOL.toFixed(4)} SOL`,
  });

  // Pre-flight simulation on Devnet RPC
  const simBlockhash = (await connection.getLatestBlockhash("confirmed")).blockhash;
  const simMessage = new TransactionMessage({
    payerKey: userPublicKey,
    recentBlockhash: simBlockhash,
    instructions: [
      SystemProgram.transfer({
        fromPubkey: userPublicKey,
        toPubkey: userPublicKey,
        lamports: testTransferLamports,
      }),
      buildMemoInstruction(userPublicKey, parsedAmount),
    ],
  }).compileToV0Message();

  const simTx = new VersionedTransaction(simMessage);
  const simResult = await connection.simulateTransaction(simTx, {
    sigVerify: false,
    replaceRecentBlockhash: true,
  });

  if (simResult.value.err) {
    const logs = (simResult.value.logs || []).join(" | ");
    throw new Error(`SIMULATION_FAILED: ${JSON.stringify(simResult.value.err)} | Logs: ${logs || "none"}`);
  }

  const simulationLogs = simResult.value.logs || [];
  const unitsConsumed = simResult.value.unitsConsumed || 0;
  diagnostics.push({
    step: "5. Pre-Flight Simulation",
    status: "ok",
    detail: `Passed (${unitsConsumed} compute units consumed)`,
  });

  // Ambil blockhash paling baru tepat sebelum tanda tangan wallet
  const { blockhash, lastValidBlockHeight } = await connection.getLatestBlockhash("confirmed");
  const signMessageV0 = new TransactionMessage({
    payerKey: userPublicKey,
    recentBlockhash: blockhash,
    instructions: [
      SystemProgram.transfer({
        fromPubkey: userPublicKey,
        toPubkey: userPublicKey,
        lamports: testTransferLamports,
      }),
      buildMemoInstruction(userPublicKey, parsedAmount),
    ],
  }).compileToV0Message();

  const transactionToSign = new VersionedTransaction(signMessageV0);
  diagnostics.push({
    step: "6. Fresh Blockhash Ready",
    status: "ok",
    detail: `Blockhash ${blockhash.slice(0, 10)}... assigned right before signing.`,
  });

  let signature = "";
  try {
    if (typeof provider.signTransaction === "function") {
      const signedTx = await provider.signTransaction(transactionToSign);
      diagnostics.push({
        step: "7. Wallet Signature",
        status: "ok",
        detail: "Signed by user wallet.",
      });

      signature = await connection.sendRawTransaction(signedTx.serialize(), {
        skipPreflight: true,
        maxRetries: 5,
      });
    } else {
      const res = await provider.signAndSendTransaction(transactionToSign);
      signature = typeof res === "string" ? res : res.signature;
    }
  } catch (walletErr: any) {
    const code = walletErr?.code ? ` [code: ${walletErr.code}]` : "";
    const rawMsg = walletErr?.message || String(walletErr);
    throw new Error(
      `WALLET_SIGN_OR_SEND_ERROR${code}: ${rawMsg}. (Pastikan Phantom Testnet Mode -> Solana Devnet aktif dan klik Confirm/Proceed jika ada peringatan domain baru.)`
    );
  }

  diagnostics.push({
    step: "8. Broadcast to Devnet",
    status: "ok",
    detail: `Signature: ${signature}`,
  });

  const confirmation = await connection.confirmTransaction(
    {
      signature,
      blockhash,
      lastValidBlockHeight,
    },
    "confirmed"
  );

  if (confirmation.value.err) {
    throw new Error(`ONCHAIN_EXECUTION_ERROR: ${JSON.stringify(confirmation.value.err)}`);
  }

  diagnostics.push({
    step: "9. Confirmed On-Chain",
    status: "ok",
    detail: "Confirmed at 'confirmed' commitment level.",
  });

  return {
    signature,
    userAddress: userPublicKey.toBase58(),
    network: "devnet",
    balanceBeforeSOL: balanceSOL,
    simulationUnitsConsumed: unitsConsumed,
    simulationLogs,
    diagnostics,
  };
}
