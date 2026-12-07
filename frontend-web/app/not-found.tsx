import Link from 'next/link';

export default function NotFound() {
  return (
    <div className="min-h-[75vh] flex flex-col items-center justify-center px-4 text-center">
      <div className="relative mb-6">
        <span className="text-8xl md:text-9xl font-extrabold tracking-widest text-slate-900 select-none">
          404
        </span>
        <div className="absolute inset-0 flex items-center justify-center">
          <span className="text-2xl md:text-3xl font-bold bg-gradient-to-r from-[#ECC465] to-[#DFB758] bg-clip-text text-transparent">
            Halaman Tidak Ditemukan
          </span>
        </div>
      </div>

      <p className="max-w-md text-sm md:text-base text-slate-400 mb-8 font-mono">
        Rute atau halaman yang Anda akses tidak terdaftar di QuantumDEX.
      </p>

      <div className="flex flex-wrap items-center justify-center gap-4">
        <Link
          href="/"
          className="px-5 py-2.5 rounded-lg bg-gradient-to-r from-[#ECC465] to-[#C99738] text-black font-semibold text-xs tracking-wider uppercase transition hover:brightness-110 shadow-lg shadow-[#ECC465]/10"
        >
          Kembali ke Trade
        </Link>
        <Link
          href="/yield"
          className="px-5 py-2.5 rounded-lg border border-cyan-800/80 bg-cyan-950/40 text-cyan-400 font-semibold text-xs tracking-wider uppercase transition hover:bg-cyan-900/50"
        >
          Aave Yield
        </Link>
      </div>
    </div>
  );
}
