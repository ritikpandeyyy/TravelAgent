"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { AppLayout } from "@/components/layout/AppLayout";
import { StatusBadge } from "@/components/ui/Badge";
import { Spinner } from "@/components/ui/Spinner";
import { BudgetChart } from "@/components/budget/BudgetChart";
import { DayCard } from "@/components/itinerary/DayCard";
import { tripsApi } from "@/lib/trips";
import { useAuthStore } from "@/store/auth";
import { getAccessToken } from "@/lib/auth";
import type { Trip, PlanData } from "@/types/trip";
import { PLAN_KEY } from "@/types/trip";

type Tab = "overview" | "itinerary" | "budget" | "packing" | "export";

export default function TripDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const [trip, setTrip] = useState<Trip | null>(null);
  const [plan, setPlan] = useState<PlanData | null>(null);
  const [tab, setTab] = useState<Tab>("overview");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [exportState, setExportState] = useState<"idle" | "loading" | "done" | "error">("idle");

  useEffect(() => {
    if (!id) return;
    tripsApi.get(id).then((t) => {
      setTrip(t);
      setLoading(false);
      // Load cached AI plan for this specific trip only
      if (user?.id) {
        const raw = localStorage.getItem(PLAN_KEY(user.id, id));
        if (raw) {
          try { setPlan(JSON.parse(raw)); } catch { /* ignore */ }
        }
      }
    }).catch((err) => {
      setError(err?.response?.status === 404 ? "Trip not found" : "Failed to load trip");
      setLoading(false);
    });
  }, [id, user?.id]);

  async function handleDownloadPdf() {
    if (!plan) return;
    setExportState("loading");
    const token = getAccessToken();
    try {
      const res = await fetch("/api/exports/pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ trip_id: id, plan_data: plan }),
      });
      const { task_id } = await res.json();
      // Poll until done
      for (let i = 0; i < 20; i++) {
        await new Promise((r) => setTimeout(r, 1500));
        const s = await fetch(`/api/exports/status/${task_id}`, { headers: { Authorization: `Bearer ${token}` } });
        const d = await s.json();
        if (d.status === "success") {
          window.open(`/api/exports/download/${task_id}`, "_blank");
          setExportState("done");
          return;
        }
        if (d.status === "failure") break;
      }
      setExportState("error");
    } catch { setExportState("error"); }
  }

  if (loading) return <AppLayout><div className="flex justify-center py-20"><Spinner /></div></AppLayout>;
  if (error || !trip) {
    return (
      <AppLayout>
        <div className="text-center py-20">
          <p className="text-slate-400">{error ?? "Something went wrong"}</p>
          <button onClick={() => router.push("/trips")} className="mt-4 text-blue-400 hover:text-blue-300 text-sm">
            ← Back to trips
          </button>
        </div>
      </AppLayout>
    );
  }

  const TABS: Array<{ id: Tab; label: string; disabled?: boolean }> = [
    { id: "overview",   label: "Overview" },
    { id: "itinerary",  label: "Itinerary", disabled: !plan?.itinerary?.days?.length },
    { id: "budget",     label: "Budget",    disabled: !plan?.budget_breakdown },
    { id: "packing",    label: "Packing",   disabled: !plan?.packing_list?.length },
    { id: "export",     label: "Export" },
  ];

  return (
    <AppLayout>
      <div className="space-y-6 max-w-4xl mx-auto">
        {/* Breadcrumb + header */}
        <div>
          <div className="flex items-center gap-2 text-sm text-slate-500 mb-3">
            <Link href="/trips" className="hover:text-slate-300">Trips</Link>
            <span>/</span>
            <span className="text-slate-300 truncate">{trip.destination}</span>
          </div>
          <div className="flex items-start justify-between gap-4 flex-wrap">
            <div>
              <h1 className="text-2xl font-bold text-white">{trip.destination}</h1>
              <div className="flex items-center gap-3 mt-2 flex-wrap">
                <StatusBadge status={trip.status} />
                {trip.duration_days && <span className="text-sm text-slate-400">{trip.duration_days} days</span>}
                {trip.travel_style && <span className="text-sm text-slate-400 capitalize">{trip.travel_style}</span>}
                {trip.group_size > 1 && <span className="text-sm text-slate-400">{trip.group_size} people</span>}
              </div>
            </div>
            <Link
              href={`/plan?trip_id=${trip.id}`}
              className="flex items-center gap-1.5 px-4 py-2 bg-blue-600 hover:bg-blue-700 rounded-lg text-sm font-medium transition-colors whitespace-nowrap"
            >
              ⚡ {plan ? "Regenerate Plan" : "Generate AI Plan"}
            </Link>
          </div>
        </div>

        {!plan && (
          <div className="bg-blue-950/30 border border-blue-700/40 rounded-xl px-5 py-4 flex items-center gap-4">
            <span className="text-2xl">⚡</span>
            <div>
              <p className="text-blue-200 font-medium text-sm">No AI plan generated yet</p>
              <p className="text-blue-300/60 text-xs mt-0.5">
                Generate a plan to unlock itinerary, budget charts, and packing list.
              </p>
            </div>
          </div>
        )}

        {/* Tabs */}
        <div className="flex gap-1 bg-slate-900 border border-slate-800 rounded-xl p-1">
          {TABS.map(({ id: tid, label, disabled }) => (
            <button
              key={tid}
              onClick={() => !disabled && setTab(tid)}
              disabled={disabled}
              className={`flex-1 py-2 text-xs sm:text-sm font-medium rounded-lg transition-colors ${
                tab === tid
                  ? "bg-slate-800 text-white"
                  : disabled
                  ? "text-slate-700 cursor-not-allowed"
                  : "text-slate-400 hover:text-white hover:bg-slate-800/50"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {/* Tab content */}
        {tab === "overview" && <OverviewTab trip={trip} plan={plan} />}
        {tab === "itinerary" && plan && <ItineraryTab plan={plan} />}
        {tab === "budget" && plan && <BudgetTab plan={plan} tripBudget={trip.budget_total} />}
        {tab === "packing" && plan && <PackingTab plan={plan} />}
        {tab === "export" && (
          <ExportTab
            trip={trip}
            plan={plan}
            exportState={exportState}
            onPdf={handleDownloadPdf}
          />
        )}
      </div>
    </AppLayout>
  );
}

// ─── Tab components ────────────────────────────────────────────────────────

function OverviewTab({ trip, plan }: { trip: Trip; plan: PlanData | null }) {
  return (
    <div className="space-y-4">
      {/* Trip metadata */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
        <h3 className="font-semibold text-slate-200 mb-4">Trip Details</h3>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 text-sm">
          {[
            { label: "Destination",    value: trip.destination },
            { label: "Budget",         value: trip.budget_total ? `₹${trip.budget_total.toLocaleString("en-IN")}` : "—" },
            { label: "Duration",       value: trip.duration_days ? `${trip.duration_days} days` : "—" },
            { label: "Start date",     value: trip.start_date ? new Date(trip.start_date).toLocaleDateString("en-IN", { dateStyle: "medium" }) : "—" },
            { label: "End date",       value: trip.end_date ? new Date(trip.end_date).toLocaleDateString("en-IN", { dateStyle: "medium" }) : "—" },
            { label: "Travel style",   value: trip.travel_style ?? "—" },
            { label: "Group size",     value: `${trip.group_size} ${trip.group_size === 1 ? "person" : "people"}` },
            { label: "Interests",      value: trip.interests?.join(", ") || "—" },
          ].map(({ label, value }) => (
            <div key={label}>
              <p className="text-slate-500 text-xs mb-0.5">{label}</p>
              <p className="text-slate-200 capitalize">{value}</p>
            </div>
          ))}
        </div>
        {trip.notes && (
          <div className="mt-4 pt-4 border-t border-slate-800">
            <p className="text-slate-500 text-xs mb-1">Notes</p>
            <p className="text-slate-300 text-sm">{trip.notes}</p>
          </div>
        )}
      </div>

      {/* AI plan summary */}
      {plan && (
        <div className="space-y-3">
          {!!plan.destination_info?.overview && (
            <InfoCard icon="📍" title="Destination" text={String(plan.destination_info.overview)} />
          )}
          {plan.weather_info && Object.keys(plan.weather_info).length > 0 && (
            <InfoCard
              icon="🌤"
              title="Weather"
              text={[
                plan.weather_info.season ? `Season: ${String(plan.weather_info.season)}` : "",
                plan.weather_info.temperature ? `Temp: ${String(plan.weather_info.temperature)}` : "",
                plan.weather_info.clothing_advice ? String(plan.weather_info.clothing_advice) : "",
              ].filter(Boolean).join(" · ")}
            />
          )}
          {!!plan.visa_info?.visa_type && (
            <InfoCard icon="🛂" title="Visa" text={String(plan.visa_info.visa_type)} />
          )}
          <div className="bg-slate-900 border border-slate-800 rounded-xl px-5 py-3 flex items-center justify-between">
            <div className="flex items-center gap-2 text-sm text-slate-400">
              <span className="text-green-400">✓</span>
              {plan.agents_completed?.length ?? 0} of 12 AI agents completed
            </div>
            <span className="text-xs text-slate-500">
              {plan.generated_at ? new Date(plan.generated_at).toLocaleDateString() : ""}
            </span>
          </div>
        </div>
      )}
    </div>
  );
}

function InfoCard({ icon, title, text }: { icon: string; title: string; text: string }) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl px-5 py-4 flex gap-3">
      <span className="text-xl flex-shrink-0">{icon}</span>
      <div>
        <p className="text-xs text-slate-500 mb-0.5">{title}</p>
        <p className="text-sm text-slate-300">{text}</p>
      </div>
    </div>
  );
}

function ItineraryTab({ plan }: { plan: PlanData }) {
  const days = plan.itinerary?.days ?? [];
  if (days.length === 0) {
    return <p className="text-slate-400 text-sm py-8 text-center">No day-by-day itinerary available.</p>;
  }
  return (
    <div className="space-y-2">
      {plan.itinerary?.overview && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl px-5 py-4 mb-4">
          <p className="text-sm text-slate-300">{plan.itinerary.overview}</p>
        </div>
      )}
      {days.map((d, i) => <DayCard key={d.day} day={d} defaultOpen={i === 0} />)}
      {plan.itinerary?.tips && plan.itinerary.tips.length > 0 && (
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5 mt-4">
          <p className="text-sm font-medium text-slate-300 mb-2">Travel Tips</p>
          <ul className="space-y-1.5">
            {plan.itinerary.tips.map((t, i) => (
              <li key={i} className="text-sm text-slate-400 flex gap-2">
                <span className="text-blue-400 mt-0.5 flex-shrink-0">•</span>
                <span>{t}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

function BudgetTab({ plan, tripBudget }: { plan: PlanData; tripBudget: number | null }) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-6">
      <h3 className="font-semibold text-slate-200 mb-6">Budget Breakdown</h3>
      <BudgetChart budgetBreakdown={plan.budget_breakdown} totalBudget={tripBudget ?? undefined} />
    </div>
  );
}

function PackingTab({ plan }: { plan: PlanData }) {
  const [checked, setChecked] = useState<Set<number>>(new Set());
  const items = plan.packing_list ?? [];

  function toggle(i: number) {
    setChecked((prev) => {
      const next = new Set(prev);
      next.has(i) ? next.delete(i) : next.add(i);
      return next;
    });
  }

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
      <div className="flex items-center justify-between mb-4">
        <h3 className="font-semibold text-slate-200">Packing Checklist</h3>
        <span className="text-xs text-slate-400">{checked.size}/{items.length} packed</span>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
        {items.map((item, i) => (
          <button
            key={i}
            onClick={() => toggle(i)}
            className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-left transition-colors ${
              checked.has(i)
                ? "bg-green-950/40 border border-green-700/40 text-green-300"
                : "bg-slate-800 border border-slate-700 text-slate-300 hover:border-slate-600"
            }`}
          >
            <span className={`w-4 h-4 rounded border flex-shrink-0 flex items-center justify-center text-xs ${
              checked.has(i) ? "bg-green-500 border-green-500 text-white" : "border-slate-500"
            }`}>
              {checked.has(i) ? "✓" : ""}
            </span>
            <span className={`text-sm ${checked.has(i) ? "line-through opacity-60" : ""}`}>{item}</span>
          </button>
        ))}
      </div>
      {checked.size === items.length && items.length > 0 && (
        <div className="mt-4 text-center text-green-400 text-sm font-medium">
          ✓ All packed! Have a great trip!
        </div>
      )}
    </div>
  );
}

function ExportTab({
  trip,
  plan,
  exportState,
  onPdf,
}: {
  trip: Trip;
  plan: PlanData | null;
  exportState: string;
  onPdf: () => void;
}) {
  return (
    <div className="bg-slate-900 border border-slate-800 rounded-xl p-6 space-y-4">
      <h3 className="font-semibold text-slate-200">Export Options</h3>

      {!plan && (
        <p className="text-slate-400 text-sm">
          Generate an AI plan first to enable exports.{" "}
          <Link href={`/plan?trip_id=${trip.id}`} className="text-blue-400 hover:underline">
            Generate now →
          </Link>
        </p>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
        <ExportOption
          icon="📄"
          title="Download PDF"
          desc="Full travel guide as PDF"
          disabled={!plan}
          state={exportState as "idle" | "loading" | "done" | "error"}
          onClick={onPdf}
        />
        <ExportOption
          icon="📅"
          title="Calendar (.ics)"
          desc="Add to Google Calendar"
          disabled={!plan}
          state="idle"
          onClick={() => alert("Use the /plan page export panel to download .ics")}
        />
        <ExportOption
          icon="💬"
          title="Open in Chat"
          desc="Modify with AI chat"
          disabled={false}
          state="idle"
          onClick={() => window.location.href = `/chat?trip_id=${trip.id}`}
        />
      </div>
    </div>
  );
}

function ExportOption({
  icon, title, desc, disabled, state, onClick,
}: {
  icon: string;
  title: string;
  desc: string;
  disabled: boolean;
  state: "idle" | "loading" | "done" | "error";
  onClick: () => void;
}) {
  return (
    <button
      onClick={onClick}
      disabled={disabled || state === "loading"}
      className={`flex flex-col gap-2 p-4 rounded-xl border text-left transition-all ${
        disabled
          ? "border-slate-800 text-slate-600 cursor-not-allowed"
          : state === "done"
          ? "border-green-700/50 bg-green-950/30 text-green-300"
          : state === "error"
          ? "border-red-700/50 bg-red-950/30 text-red-300"
          : "border-slate-700 hover:border-blue-500/50 hover:bg-slate-800/50"
      }`}
    >
      <span className="text-2xl">{icon}</span>
      <div>
        <p className="text-sm font-medium">
          {state === "loading" ? "Working…" : state === "done" ? "Done!" : state === "error" ? "Failed" : title}
        </p>
        <p className="text-xs text-slate-500 mt-0.5">{desc}</p>
      </div>
    </button>
  );
}
