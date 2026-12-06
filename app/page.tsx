export default function Home() {
  return (
    <main className="relative flex min-h-svh flex-col items-center justify-center overflow-hidden px-6">
      <div
        aria-hidden
        className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-[32rem] bg-[radial-gradient(60%_50%_at_50%_0%,rgba(59,130,246,0.16),transparent_70%)]"
      />

      <h1 className="text-6xl font-semibold tracking-tight text-slate-900 sm:text-8xl">
        ReviewFlow
      </h1>

      <p className="mt-6 max-w-md text-balance text-center text-xl text-slate-600 sm:text-2xl">
        Get 5-star Google reviews on autopilot.
      </p>

      <a
        href="/login"
        className="mt-12 inline-flex items-center justify-center rounded-full bg-blue-500 px-9 py-4 text-base font-semibold text-white shadow-lg shadow-blue-500/40 transition-colors duration-200 hover:bg-blue-600 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-blue-500"
      >
        Start Free Trial
      </a>

      <p className="mt-6 text-sm text-slate-400">No credit card required</p>
    </main>
  );
}
