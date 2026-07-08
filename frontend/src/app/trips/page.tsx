"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { AppLayout } from "@/components/layout/AppLayout";
import { StatusBadge } from "@/components/ui/Badge";
import { Spinner } from "@/components/ui/Spinner";
import { tripsApi } from "@/lib/trips";
import type { Trip, TripStatus } from "@/types/trip";

const STATUS_FILTERS: Array<{ value: TripStatus | "all"; label: string }> = [
  { value: "all",       label: "All" },
  { value: "draft",     label: "Draft" },
  { value: "planning",  label: "Planning" },
  { value: "planned",   label: "Planned" },
  { value: "active",    label: "Active" },
  { value: "completed", label: "Completed" },
];

export default function TripsPage() {
  const [trips, setTrips] = useState<Trip[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<TripStatus | "all">("all");
  const [deleting, setDeleting] = useState<string | null>(null);

  useEffect(() => {
    setLoading(true);
    tripsApi.list(1, 50).then((res) => {
      setTrips(res.items);
      setTotal(res.total);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  const filtered = filter === "all" ? trips : trips.filter((t) => t.status === filter);

  async function handleDelete(id: string) {
    if (!confirm("Delete this trip? This cannot be undone.")) return;
    setDeleting(id);
    try {
      await tripsApi.delete(id);
      setTrips((prev) => prev.filter((t) => t.id !== id));
    } finally {
      setDeleting(null);
    }
  }

  return (
    <AppLayout>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold text-white">My Trips</h1>
            <p className="text-slate-400 text-sm mt-0.5">{total} trip{total !== 1 ? "s" : ""} total</p>
          </div>
          <Link
            href="/trips/new"
            className="flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-sm font-medium transition-colors"
          >
            <span>＋</span> New Trip
          </Link>
        </div>

        {/* Filters */}
        <div className="flex gap-2 flex-wrap">
          {STATUS_FILTERS.map(({ value, label }) => (
            <button
              key={value}
              onClick={() => setFilter(value)}
              className={`px-3 py-1.5 rounded-full text-xs font-medium transition-colors ${
                filter === value
                  ? "bg-blue-600 text-white"
                  : "bg-slate-800 text-slate-400 hover:bg-slate-700 hover:text-white"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {/* Trip list */}
        {loading ? (
          <div className="flex justify-center py-20"><Spinner /></div>
        ) : filtered.length === 0 ? (
          <div className="bg-slate-900 border border-dashed border-slate-700 rounded-xl p-12 text-center">
            <p className="text-4xl mb-3">🗺️</p>
            <p className="font-medium text-white mb-1">
              {filter === "all" ? "No trips yet" : `No ${filter} trips`}
            </p>
            <p className="text-slate-400 text-sm mb-5">
              {filter === "all" ? "Create your first trip or generate an AI plan" : "Change the filter above to see other trips"}
            </p>
            {filter === "all" && (
              <div className="flex gap-3 justify-center">
                <Link href="/trips/new" className="px-4 py-2 bg-slate-700 hover:bg-slate-600 rounded-lg text-sm font-medium transition-colors">
                  Create Trip
                </Link>
                <Link href="/plan" className="px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg text-sm font-medium transition-colors">
                  ⚡ AI Plan
                </Link>
              </div>
            )}
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {filtered.map((trip) => (
              <TripCard key={trip.id} trip={trip} onDelete={handleDelete} deleting={deleting === trip.id} />
            ))}
          </div>
        )}
      </div>
    </AppLayout>
  );
}

function TripCard({
  trip,
  onDelete,
  deleting,
}: {
  trip: Trip;
  onDelete: (id: string) => void;
  deleting: boolean;
}) {
  return (
    <div className="bg-slate-900 border border-slate-800 hover:border-slate-700 rounded-xl overflow-hidden transition-colors">
      {/* Card top — gradient by style */}
      <div className="h-2 bg-gradient-to-r from-blue-500 to-violet-500" />

      <div className="p-5">
        <div className="flex items-start justify-between gap-2 mb-3">
          <div className="min-w-0">
            <h3 className="font-semibold text-white truncate">{trip.destination}</h3>
            <p className="text-xs text-slate-500 mt-0.5">
              {trip.travel_style ?? "leisure"} · {trip.group_size} pax
            </p>
          </div>
          <StatusBadge status={trip.status} />
        </div>

        <div className="grid grid-cols-2 gap-2 text-xs text-slate-400 mb-4">
          <div>
            <span className="block text-slate-600">Duration</span>
            <span className="text-slate-300">{trip.duration_days ? `${trip.duration_days} days` : "—"}</span>
          </div>
          <div>
            <span className="block text-slate-600">Budget</span>
            <span className="text-slate-300">
              {trip.budget_total ? `₹${(trip.budget_total / 1000).toFixed(0)}K` : "—"}
            </span>
          </div>
          <div>
            <span className="block text-slate-600">Depart</span>
            <span className="text-slate-300">
              {trip.start_date ? new Date(trip.start_date).toLocaleDateString("en-IN", { day: "numeric", month: "short" }) : "—"}
            </span>
          </div>
          <div>
            <span className="block text-slate-600">Created</span>
            <span className="text-slate-300">
              {new Date(trip.created_at).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}
            </span>
          </div>
        </div>

        <div className="flex gap-2">
          <Link
            href={`/trips/${trip.id}`}
            className="flex-1 text-center py-2 rounded-lg bg-slate-800 hover:bg-slate-700 text-sm font-medium transition-colors"
          >
            View
          </Link>
          <Link
            href={`/plan?trip_id=${trip.id}`}
            className="flex-1 text-center py-2 rounded-lg bg-blue-600/20 hover:bg-blue-600/40 text-blue-300 text-sm font-medium transition-colors"
          >
            ⚡ Plan
          </Link>
          <button
            onClick={() => onDelete(trip.id)}
            disabled={deleting}
            className="p-2 rounded-lg text-slate-500 hover:text-red-400 hover:bg-red-950/30 transition-colors disabled:opacity-40"
            title="Delete trip"
          >
            {deleting ? "…" : "✕"}
          </button>
        </div>
      </div>
    </div>
  );
}
