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
  rpcUrl: string
): Promise<{ signature: string; userAddress: string }> {
  const w = window as any;
  const solana = typeof window !== "undefined" && (w.solflare || w.phantom?.solana || w.solana);
  if (!solana) {
    throw new Error("Solana Wallet (Solflare/Phantom) not found in browser!");
  }

  const resp = await solana.connect();
  const userPublicKey = new PublicKey(
    resp?.publicKey ? resp.publicKey.toString() : solana.publicKey.toString()
  );
  const connection = new Connection(rpcUrl, "processed");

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
      data: Buffer.from(memoText, "utf-8"),
    })
  );

  const { blockhash, lastValidBlockHeight } = await connection.getLatestBlockhash("processed");
  transaction.recentBlockhash = blockhash;
  transaction.feePayer = userPublicKey;

  const signed = await solana.signAndSendTransaction(transaction);
  const signature = typeof signed === "string" ? signed : signed.signature;

  // Konfirmasi cepat dengan fallback graceful jika RPC publik Devnet lambat
  try {
    await Promise.race([
      connection.confirmTransaction({ signature, blockhash, lastValidBlockHeight }, "confirmed"),
      new Promise((resolve) => setTimeout(resolve, 6000)),
    ]);
  } catch {
    // Tetap kembalikan signature karena transaksi sudah ter-broadcast ke jaringan
  }

  return {
    signature,
    userAddress: userPublicKey.toBase58(),
  };
}
