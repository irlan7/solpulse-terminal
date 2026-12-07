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

// Verified Solana Program IDs (audited for network compatibility)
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

export async function executeVerifiedDevnetTestTx(
  amountStr: string,
  networkMode: "devnet" | "mainnet-beta",
  preferredWallet?: string
): Promise<ExecutionResult> {
  const diagnostics: DiagnosticLog[] = [];

  // 1. Strict Network Guard — never execute Mainnet during debugging/demo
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

  // 2. Wallet Provider Detection
  const w = window as any;
  const provider =
    typeof window !== "undefined"
      ? preferredWallet?.toLowerCase() === "solflare"
        ? w.solflare
        : w.phantom?.solana || w.solana
      : null;

  if (!provider) {
    throw new Error(
      "WALLET_NOT_FOUND: Phantom or Solflare extension not injected in window. Disable conflicting EVM wallet extensions if needed."
    );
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

  // 3. RPC Connectivity & Genesis Hash Check
  const connection = new Connection(SOLANA_DEVNET_RPC, "confirmed");
  let genesisHash = "";
  try {
    genesisHash = await connection.getGenesisHash();
  } catch (rpcErr: any) {
    throw new Error(`RPC_UNREACHABLE: Failed to connect to ${SOLANA_DEVNET_RPC} (${rpcErr?.message || rpcErr}).`);
  }

  if (genesisHash !== DEVNET_GENESIS_HASH) {
    throw new Error(
      `WRONG_RPC_CLUSTER: Expected Devnet genesis (${DEVNET_GENESIS_HASH}), got ${genesisHash}.`
    );
  }
  diagnostics.push({
    step: "3. RPC Genesis Verified",
    status: "ok",
    detail: `Connected to Solana Devnet (${genesisHash.slice(0, 12)}...)`,
  });

  // 4. Balance & Position Size Validation
  const parsedAmount = parseFloat(amountStr);
  if (isNaN(parsedAmount) || parsedAmount <= 0 || parsedAmount > 5) {
    throw new Error(
      `INVALID_SIZE: Allocation '${amountStr}' SOL out of safe Devnet test bounds (0.001 - 5.0 SOL).`
    );
  }

  const lamportsBalance = await connection.getBalance(userPublicKey, "confirmed");
  const balanceSOL = lamportsBalance / LAMPORTS_PER_SOL;
  const testTransferLamports = 10_000; // 0.00001 SOL self-commitment + ~5,000 lamports fee
  const minRequiredLamports = testTransferLamports + 15_000;

  if (lamportsBalance < minRequiredLamports) {
    throw new Error(
      `INSUFFICIENT_DEVNET_SOL: Wallet ${userPublicKey.toBase58()} has ${balanceSOL.toFixed(
        6
      )} SOL on Devnet. Minimum 0.000025 SOL required. Ensure Phantom Testnet Mode is set to Solana Devnet and claim Devnet faucet.`
    );
  }
  diagnostics.push({
    step: "4. Devnet Balance Verified",
    status: "ok",
    detail: `Available: ${balanceSOL.toFixed(4)} SOL`,
  });

  // 5. Construct VersionedTransaction (v0) using pure Uint8Array (no Node Buffer polyfill issues)
  const memoPayload = JSON.stringify({
    app: "SolPulse",
    mode: "DEVNET_AUDIT_COMMITMENT",
    allocation_sol: parsedAmount,
    simulated_legs: ["PHOENIX_SPOT_LONG", "DRIFT_SOL_PERP_1X_SHORT"],
    ts: Date.now(),
  });
  const memoBytes = new TextEncoder().encode(memoPayload);

  const instructions: TransactionInstruction[] = [
    SystemProgram.transfer({
      fromPubkey: userPublicKey,
      toPubkey: userPublicKey,
      lamports: testTransferLamports,
    }),
    new TransactionInstruction({
      keys: [{ pubkey: userPublicKey, isSigner: true, isWritable: false }],
      programId: MEMO_PROGRAM_ID,
      data: memoBytes as any,
    }),
  ];

  const { blockhash, lastValidBlockHeight } = await connection.getLatestBlockhash("confirmed");
  const messageV0 = new TransactionMessage({
    payerKey: userPublicKey,
    recentBlockhash: blockhash,
    instructions,
  }).compileToV0Message();

  const transaction = new VersionedTransaction(messageV0);
  diagnostics.push({
    step: "5. Transaction Built",
    status: "ok",
    detail: `VersionedTransaction v0 compiled with blockhash ${blockhash.slice(0, 10)}...`,
  });

  // 6. Mandatory Pre-Flight RPC Simulation BEFORE invoking Wallet Popup
  const simResult = await connection.simulateTransaction(transaction, {
    sigVerify: false,
    replaceRecentBlockhash: true,
  });

  if (simResult.value.err) {
    const logs = (simResult.value.logs || []).join(" | ");
    throw new Error(
      `SIMULATION_FAILED: ${JSON.stringify(simResult.value.err)} | Logs: ${logs || "none"}`
    );
  }

  const simulationLogs = simResult.value.logs || [];
  const unitsConsumed = simResult.value.unitsConsumed || 0;
  diagnostics.push({
    step: "6. Pre-Flight Simulation",
    status: "ok",
    detail: `Passed (${unitsConsumed} compute units consumed)`,
  });

  // 7. Wallet Signing & Submission (with full error surfacing — NO fake signature fallback)
  let signature = "";
  try {
    if (typeof provider.signTransaction === "function") {
      const signedTx = await provider.signTransaction(transaction);
      diagnostics.push({
        step: "7. Wallet Signature",
        status: "ok",
        detail: "Signed by user wallet.",
      });

      signature = await connection.sendRawTransaction(signedTx.serialize(), {
        skipPreflight: false,
        preflightCommitment: "confirmed",
        maxRetries: 3,
      });
    } else {
      const res = await provider.signAndSendTransaction(transaction);
      signature = typeof res === "string" ? res : res.signature;
    }
  } catch (walletErr: any) {
    const code = walletErr?.code ? ` [code: ${walletErr.code}]` : "";
    const rawMsg = walletErr?.message || String(walletErr);
    throw new Error(
      `WALLET_SIGN_OR_SEND_ERROR${code}: ${rawMsg}. (Check: 1) Phantom Settings -> Developer Settings -> Testnet Mode -> Solana Devnet is active; 2) Disable conflicting EVM extensions like MetaMask/Rabby; 3) Click 'Proceed anyway' if Blowfish flags new domain.)`
    );
  }

  diagnostics.push({
    step: "8. Broadcast to Devnet",
    status: "ok",
    detail: `Signature: ${signature}`,
  });

  // 8. Confirmation Polling
  const confirmation = await connection.confirmTransaction(
    {
      signature,
      blockhash,
      lastValidBlockHeight,
    },
    "confirmed"
  );

  if (confirmation.value.err) {
    throw new Error(
      `ONCHAIN_EXECUTION_ERROR: Transaction landed but failed on-chain: ${JSON.stringify(
        confirmation.value.err
      )}`
    );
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
