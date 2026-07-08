import Link from "next/link";

export default function HomePage() {
  return (
    <div className="min-h-screen bg-slate-950 text-white flex flex-col">
      {/* Navbar */}
      <nav className="border-b border-slate-800/60 px-6 h-14 flex items-center justify-between max-w-6xl mx-auto w-full">
        <span className="text-lg font-bold">
          Voyager<span className="text-brand-500">AI</span>
        </span>
        <div className="flex items-center gap-3">
          <Link
            href="/login"
            className="text-sm text-slate-400 hover:text-white transition-colors px-3 py-1.5"
          >
            Sign in
          </Link>
          <Link
            href="/register"
            className="text-sm bg-brand-600 hover:bg-brand-500 transition-colors text-white px-4 py-1.5 rounded-lg"
          >
            Get started free
          </Link>
        </div>
      </nav>

      {/* Hero */}
      <main className="flex-1 flex flex-col items-center justify-center px-6 text-center max-w-3xl mx-auto">
        <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-brand-700 bg-brand-950 px-4 py-1.5 text-sm text-brand-400">
          🤖 Powered by 12 specialised AI agents
        </div>

        <h1 className="text-5xl sm:text-6xl font-bold tracking-tight mb-5 leading-tight">
          Plan your perfect trip{" "}
          <span className="text-brand-500">with AI</span>
        </h1>

        <p className="text-lg text-slate-400 mb-10 max-w-xl">
          Describe where you want to go. Our multi-agent AI handles flights, hotels, budget,
          weather, activities, and builds you a complete itinerary — in seconds.
        </p>

        <div className="flex flex-col sm:flex-row gap-3">
          <Link
            href="/register"
            className="bg-brand-600 hover:bg-brand-500 transition-colors text-white font-medium px-8 py-3 rounded-xl text-base"
          >
            Start planning for free
          </Link>
          <Link
            href="/login"
            className="border border-slate-700 hover:border-slate-500 text-slate-300 hover:text-white transition-colors font-medium px-8 py-3 rounded-xl text-base"
          >
            Sign in
          </Link>
        </div>

        {/* Agent pills */}
        <div className="mt-16 flex flex-wrap justify-center gap-2">
          {[
            "✈️ Flights", "🏨 Hotels", "💰 Budget", "🌤️ Weather",
            "🍜 Restaurants", "🎭 Activities", "🗺️ Itinerary",
            "🧳 Packing", "📋 Visa", "🚌 Local Guide",
          ].map((a) => (
            <span
              key={a}
              className="text-xs bg-slate-900 border border-slate-800 text-slate-400 px-3 py-1.5 rounded-full"
            >
              {a}
            </span>
          ))}
        </div>
      </main>

      <footer className="text-center py-6 text-slate-600 text-xs">
        VoyagerAI — Phase 1 &amp; 2 complete · Phase 3–9 in progress
      </footer>
    </div>
  );
}
