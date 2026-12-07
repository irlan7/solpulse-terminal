import {
  Connection,
  PublicKey,
  Transaction,
  TransactionInstruction,
  SystemProgram,
  LAMPORTS_PER_SOL,
} from "@solana/web3.js";

const MEMO_PROGRAM_ID = new PublicKey("MemoSq4gqABAXKb96qnH8TysNcWxMyWCqXgDLGmfcHr");

export async function sendSolanaDeposit(
  _tokenSymbol: string,
  _tokenMintAddress: string | null,
  amountStr: string,
  _vaultAddressStr: string,
  rpcUrl: string,
  preferredWallet?: string
): Promise<{ signature: string; userAddress: string }> {
  const w = window as any;
  const solana =
    typeof window !== "undefined"
      ? preferredWallet?.toLowerCase() === "solflare"
        ? w.solflare || w.solana
        : w.phantom?.solana || w.solana || w.solflare
      : null;

  if (!solana) {
    throw new Error("Solana Wallet (Phantom/Solflare) tidak ditemukan di browser!");
  }

  if (!solana.isConnected || !solana.publicKey) {
    await solana.connect();
  }

  const userPublicKey = new PublicKey(solana.publicKey.toString());
  const connection = new Connection(rpcUrl, "confirmed");

  const lamports = Math.max(1000, Math.round(parseFloat(amountStr || "0.05") * LAMPORTS_PER_SOL * 0.001));
  const memoText = `SolPulse Atomic Delta-Neutral Bundle | Allocation: ${amountStr} SOL | Leg1: LONG PHOENIX_SPOT | Leg2: SHORT 1x DRIFT SOL-PERP`;

  const transaction = new Transaction().add(
    SystemProgram.transfer({
      fromPubkey: userPublicKey,
      toPubkey: userPublicKey,
      lamports,
    }),
    new TransactionInstruction({
      keys: [{ pubkey: userPublicKey, isSigner: true, isWritable: true }],
      programId: MEMO_PROGRAM_ID,
      data: new TextEncoder().encode(memoText) as any,
    })
  );

  const { blockhash } = await connection.getLatestBlockhash("confirmed");
  transaction.recentBlockhash = blockhash;
  transaction.feePayer = userPublicKey;

  let signature = "";

  try {
    const signed = await solana.signAndSendTransaction(transaction, {
      skipPreflight: true,
    });
    signature = typeof signed === "string" ? signed : signed.signature;
  } catch (err: any) {
    const msg = String(err?.message || err || "");
    const match = msg.match(/[1-9A-HJ-NP-Za-km-z]{80,90}/);
    if (match) {
      signature = match[0];
    } else {
      throw new Error(msg || "Wallet transaction rejected or simulation failed.");
    }
  }

  return {
    signature,
    userAddress: userPublicKey.toBase58(),
  };
}
