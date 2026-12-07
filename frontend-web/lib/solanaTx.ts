import { Connection, PublicKey, Transaction, SystemProgram, LAMPORTS_PER_SOL } from "@solana/web3.js";
import {
  createTransferInstruction,
  getAssociatedTokenAddress,
  createAssociatedTokenAccountInstruction,
  getAccount
} from "@solana/spl-token";

export async function sendSolanaDeposit(
  tokenSymbol: string,
  tokenMintAddress: string | null,
  amountStr: string,
  vaultAddressStr: string,
  rpcUrl: string
): Promise<{ signature: string; userAddress: string }> {
  const solana = typeof window !== "undefined" && ((window as any).solana || (window as any).phantom?.solana);
  if (!solana) {
    throw new Error("Solana Wallet (Phantom/Solflare) tidak ditemukan di browser!");
  }

  const resp = await solana.connect();
  const userPublicKey = new PublicKey(resp.publicKey ? resp.publicKey.toString() : solana.publicKey.toString());
  const vaultPublicKey = new PublicKey(vaultAddressStr);
  const connection = new Connection(rpcUrl, "confirmed");

  const transaction = new Transaction();

  if (tokenSymbol === "SOL" || !tokenMintAddress) {
    // 1. Transfer Native SOL
    const lamports = Math.round(parseFloat(amountStr) * LAMPORTS_PER_SOL);
    transaction.add(
      SystemProgram.transfer({
        fromPubkey: userPublicKey,
        toPubkey: vaultPublicKey,
        lamports,
      })
    );
  } else {
    // 2. Transfer SPL Token (USDC / USDT)
    const mintPublicKey = new PublicKey(tokenMintAddress);
    const decimals = 6;
    const rawAmount = BigInt(Math.round(parseFloat(amountStr) * Math.pow(10, decimals)));

    const fromTokenAccount = await getAssociatedTokenAddress(mintPublicKey, userPublicKey);
    const toTokenAccount = await getAssociatedTokenAddress(mintPublicKey, vaultPublicKey);

    try {
      await getAccount(connection, toTokenAccount);
    } catch (e: any) {
      transaction.add(
        createAssociatedTokenAccountInstruction(
          userPublicKey,
          toTokenAccount,
          vaultPublicKey,
          mintPublicKey
        )
      );
    }

    transaction.add(
      createTransferInstruction(
        fromTokenAccount,
        toTokenAccount,
        userPublicKey,
        rawAmount
      )
    );
  }

  const { blockhash } = await connection.getLatestBlockhash();
  transaction.recentBlockhash = blockhash;
  transaction.feePayer = userPublicKey;

  const { signature } = await solana.signAndSendTransaction(transaction);
  await connection.confirmTransaction(signature, "confirmed");

  return {
    signature,
    userAddress: userPublicKey.toBase58(),
  };
}
