import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SolPulse — Cross-Venue Perps & Prediction Hedge Terminal on Solana",
  description: "1-Click Delta-Neutral Funding Arbitrage (Drift, Jupiter Perps, Phoenix) & PREDICT Spark Event Hedge",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="bg-[#060913] text-slate-100 antialiased selection:bg-emerald-500/30">
        {children}
      </body>
    </html>
  );
}
