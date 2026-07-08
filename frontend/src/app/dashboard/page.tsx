"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AppLayout } from "@/components/layout/AppLayout";
import { StatusBadge } from "@/components/ui/Badge";
import { Spinner } from "@/components/ui/Spinner";
import { useAuthStore } from "@/store/auth";
import { tripsApi } from "@/lib/trips";
import type { Trip } from "@/types/trip";

export default function DashboardPage() {
  const user = useAuthStore((s) => s.user);
  const [trips, setTrips] = useState<Trip[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    tripsApi.list(1, 5).then((res) => {
      setTrips(res.items);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  const greeting = () => {
    const h = new Date().getHours();
    if (h < 12) return "Good morning";
    if (h < 17) return "Good afternoon";
    return "Good evening";
  };

  return (
    <AppLayout>
      <div className="space-y-8">
        {/* Hero */}
        <div>
          <p className="text-slate-400 text-sm mb-1">{greeting()}</p>
          <h1 className="text-3xl font-bold text-white">
            {user?.full_name?.split(" ")[0] ?? user?.username} 👋
          </h1>
          <p className="text-slate-400 mt-1">Where are you headed next?</p>
        </div>

        {/* Quick actions */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            { href: "/plan",     icon: "⚡", label: "AI Plan",    sub: "12 agents" },
            { href: "/chat",     icon: "💬", label: "Chat",       sub: "Talk to AI" },
            { href: "/trips/new",icon: "＋", label: "New Trip",   sub: "Create trip" },
            { href: "/trips",    icon: "✈", label: "My Trips",   sub: `${trips.length} trips` },
          ].map((a) => (
            <Link
              key={a.href}
              href={a.href}
              className="group flex flex-col gap-2 bg-slate-900 border border-slate-800 hover:border-blue-500/50 rounded-xl p-4 transition-all"
            >
              <span className="text-2xl">{a.icon}</span>
              <div>
                <p className="font-medium text-white text-sm">{a.label}</p>
                <p className="text-xs text-slate-500 mt-0.5">{a.sub}</p>
              </div>
            </Link>
          ))}
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {[
            { label: "Total trips",     value: trips.length },
            { label: "Active",          value: trips.filter((t) => t.status === "active").length },
            { label: "Planned",         value: trips.filter((t) => t.status === "planned").length },
            { label: "Completed",       value: trips.filter((t) => t.status === "completed").length },
          ].map((s) => (
            <div key={s.label} className="bg-slate-900 border border-slate-800 rounded-xl p-4">
              <p className="text-2xl font-bold text-white">{s.value}</p>
              <p className="text-xs text-slate-500 mt-1">{s.label}</p>
            </div>
          ))}
        </div>

        {/* Recent trips */}
        <div>
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-white">Recent Trips</h2>
            <Link href="/trips" className="text-sm text-blue-400 hover:text-blue-300">
              View all →
            </Link>
          </div>

          {loading ? (
            <div className="flex justify-center py-12"><Spinner /></div>
          ) : trips.length === 0 ? (
            <div className="bg-slate-900 border border-dashed border-slate-700 rounded-xl p-10 text-center">
              <p className="text-4xl mb-3">✈️</p>
              <p className="text-white font-medium mb-1">No trips yet</p>
              <p className="text-slate-400 text-sm mb-4">Start planning your next adventure</p>
              <Link
                href="/plan"
                className="inline-flex items-center gap-2 px-5 py-2.5 bg-blue-600 hover:bg-blue-700 rounded-lg text-sm font-medium transition-colors"
              >
                ⚡ Generate AI Plan
              </Link>
            </div>
          ) : (
            <div className="space-y-3">
              {trips.map((trip) => (
                <Link
                  key={trip.id}
                  href={`/trips/${trip.id}`}
                  className="flex items-center gap-4 bg-slate-900 border border-slate-800 hover:border-slate-600 rounded-xl p-4 transition-colors group"
                >
                  <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500/20 to-violet-500/20 border border-slate-700 flex items-center justify-center text-lg flex-shrink-0">
                    ✈
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="font-medium text-white truncate">{trip.destination}</p>
                    <p className="text-xs text-slate-400 mt-0.5">
                      {trip.duration_days ? `${trip.duration_days} days` : ""}
                      {trip.start_date ? ` · ${new Date(trip.start_date).toLocaleDateString("en-IN", { month: "short", day: "numeric", year: "numeric" })}` : ""}
                    </p>
                  </div>
                  <div className="flex items-center gap-3 flex-shrink-0">
                    <StatusBadge status={trip.status} />
                    <span className="text-slate-600 group-hover:text-slate-400 text-sm">→</span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </AppLayout>
  );
}
