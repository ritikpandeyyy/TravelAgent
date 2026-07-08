"use client";

import { useState, useRef, useEffect, type ReactNode } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { getAccessToken } from "@/lib/auth";
import { useAuthStore } from "@/store/auth";
import { AppLayout } from "@/components/layout/AppLayout";
import { PLAN_KEY } from "@/types/trip";
import { tripsApi } from "@/lib/trips";
import type { Trip } from "@/types/trip";

const AGENTS = [
  { key: "planner",     label: "Trip Planner",    icon: "🧠" },
  { key: "destination", label: "Destination",      icon: "📍" },
  { key: "weather",     label: "Weather",          icon: "🌤️" },
  { key: "flight",      label: "Flights",          icon: "✈️" },
  { key: "hotel",       label: "Hotels",           icon: "🏨" },
  { key: "activity",    label: "Activities",       icon: "🎯" },
  { key: "restaurant",  label: "Restaurants",      icon: "🍜" },
  { key: "budget",      label: "Budget",           icon: "💰" },
  { key: "visa",        label: "Visa",             icon: "🛂" },
  { key: "packing",     label: "Packing List",     icon: "🧳" },
  { key: "local_guide", label: "Local Guide",      icon: "🗺️" },
  { key: "itinerary",   label: "Itinerary",        icon: "📅" },
];

type AgentStatus = "pending" | "running" | "done";

interface SSEEvent {
  event: string;
  agent?: string;
  data?: Record<string, unknown>;
  agents_completed?: string[];
  message?: string;
}

type ExportState = "idle" | "loading" | "done" | "error";

export default function PlanPage() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const tripIdParam = searchParams.get("trip_id");
  const user = useAuthStore((s) => s.user);
  const [query, setQuery] = useState("");
  const [planning, setPlanning] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [agentStatus, setAgentStatus] = useState<Record<string, AgentStatus>>({});
  const [currentAgent, setCurrentAgent] = useState<string | null>(null);
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const esRef = useRef<EventSource | null>(null);
  const [pdfState, setPdfState] = useState<ExportState>("idle");
  const [calState, setCalState] = useState<ExportState>("idle");
  const [emailState, setEmailState] = useState<ExportState>("idle");
  const [emailInput, setEmailInput] = useState("");
  const [showEmailInput, setShowEmailInput] = useState(false);
  const [linkedTrip, setLinkedTrip] = useState<Trip | null>(null);

  useEffect(() => {
    return () => { esRef.current?.close(); };
  }, []);

  // When opened from a trip's "Plan" button, fetch the trip and auto-start
  useEffect(() => {
    if (!tripIdParam) return;
    tripsApi.get(tripIdParam).then((trip) => {
      setLinkedTrip(trip);
      const parts: string[] = [];
      parts.push(`Plan a trip to ${trip.destination}`);
      if (trip.duration_days) parts.push(`for ${trip.duration_days} days`);
      if (trip.start_date) parts.push(`starting ${new Date(trip.start_date).toLocaleDateString("en-IN", { dateStyle: "medium" })}`);
      if (trip.travel_style) parts.push(`(${trip.travel_style} style)`);
      if (trip.group_size > 1) parts.push(`for ${trip.group_size} people`);
      else parts.push(`for 1 person`);
      if (trip.budget_total) parts.push(`with a budget of ₹${trip.budget_total.toLocaleString("en-IN")}`);
      if (trip.interests?.length) parts.push(`Interests: ${trip.interests.join(", ")}`);
      if (trip.food_preferences?.length) parts.push(`Food preferences: ${trip.food_preferences.join(", ")}`);
      if (trip.notes) parts.push(trip.notes);
      const autoQuery = parts.join(". ") + ".";
      startPlanWithQuery(autoQuery);
    }).catch(() => {
      // If fetch fails just let user type manually
    });
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tripIdParam]);

  function startPlanWithQuery(q: string) {
    const token = getAccessToken();
    if (!token) { router.push("/login"); return; }
    setQuery(q);
    triggerPlan(q);
  }

  function startPlan() {
    const token = getAccessToken();
    if (!token) { router.push("/login"); return; }
    if (!query.trim() || query.length < 10) {
      setError("Please describe your trip (at least 10 characters).");
      return;
    }
    triggerPlan(query);
  }

  function triggerPlan(q: string) {
    const token = getAccessToken()!;

    setPlanning(true);
    setDone(false);
    setError(null);
    setAgentStatus({});
    setCurrentAgent(null);
    setResult(null);

    const params = new URLSearchParams({ message: q, token });
    if (tripIdParam) params.set("trip_id", tripIdParam);
    const backendUrl = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
    const url = `${backendUrl}/api/plan/stream?${params.toString()}`;
    const es = new EventSource(url);
    esRef.current = es;

    const accumulated: Record<string, unknown> = {};

    es.onmessage = (e) => {
      try {
        const payload: SSEEvent = JSON.parse(e.data);

        if (payload.event === "agent_done" && payload.agent) {
          const agentKey = payload.agent;
          setAgentStatus((prev) => ({ ...prev, [agentKey]: "done" }));
          setCurrentAgent(null);
          if (payload.data) Object.assign(accumulated, payload.data);

          // Mark next agent as running
          const idx = AGENTS.findIndex((a) => a.key === agentKey);
          if (idx !== -1 && idx + 1 < AGENTS.length) {
            const nextKey = AGENTS[idx + 1].key;
            setCurrentAgent(nextKey);
            setAgentStatus((prev) => ({ ...prev, [nextKey]: "running" }));
          }
        }

        if (payload.event === "complete") {
          setResult(accumulated);
          setDone(true);
          setPlanning(false);
          setCurrentAgent(null);
          es.close();
          // Persist plan data so trip detail page can read it
          if (user?.id && typeof window !== "undefined") {
            const planData = { ...accumulated, generated_at: new Date().toISOString() };
            localStorage.setItem(PLAN_KEY(user.id, tripIdParam), JSON.stringify(planData));
          }
        }

        if (payload.event === "error") {
          setError(payload.message ?? "Planning failed");
          setPlanning(false);
          es.close();
        }
      } catch {
        // ignore parse errors
      }
    };

    es.onerror = () => {
      setError("Connection lost. Please try again.");
      setPlanning(false);
      es.close();
    };

    // Mark first agent as running immediately
    setCurrentAgent("planner");
    setAgentStatus({ planner: "running" });
  }

  const completedCount = Object.values(agentStatus).filter((s) => s === "done").length;

  const apiBase = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

  async function downloadBlob(endpoint: string, filename: string): Promise<boolean> {
    const token = getAccessToken();
    if (!token) return false;
    const res = await fetch(`${apiBase}${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: JSON.stringify({ plan_data: result }),
    });
    if (!res.ok) return false;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    return true;
  }

  async function handlePdfExport() {
    if (!result) return;
    setPdfState("loading");
    try {
      const dest = (result.destination as string | undefined)?.toLowerCase().replace(/\s+/g, "-") ?? "trip";
      const ok = await downloadBlob("/api/exports/pdf", `voyagerai-${dest}-plan.pdf`);
      setPdfState(ok ? "done" : "error");
    } catch {
      setPdfState("error");
    }
  }

  async function handleCalExport() {
    if (!result) return;
    setCalState("loading");
    try {
      const dest = (result.destination as string | undefined)?.toLowerCase().replace(/\s+/g, "-") ?? "trip";
      const ok = await downloadBlob("/api/exports/calendar", `voyagerai-${dest}-itinerary.ics`);
      setCalState(ok ? "done" : "error");
    } catch {
      setCalState("error");
    }
  }

  async function handleEmailExport() {
    if (!result || !emailInput.includes("@")) return;
    setEmailState("loading");
    try {
      const token = getAccessToken();
      const res = await fetch(`${apiBase}/api/exports/email`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
        body: JSON.stringify({ to_email: emailInput, plan_data: result, attach_pdf: true }),
      });
      if (res.ok) {
        setEmailState("done");
        setShowEmailInput(false);
      } else {
        setEmailState("error");
      }
    } catch {
      setEmailState("error");
    }
  }

  return (
    <AppLayout>
    <div className="max-w-4xl mx-auto">
        {/* Header */}
        <div className="flex items-center gap-3 mb-8">
          <h1 className="text-2xl font-bold">
            <span className="bg-gradient-to-r from-blue-400 to-violet-400 bg-clip-text text-transparent">
              AI Travel Planner
            </span>
          </h1>
          {linkedTrip && (
            <span className="text-xs bg-blue-900/50 border border-blue-700/50 text-blue-300 px-2 py-1 rounded-full">
              {linkedTrip.destination}
            </span>
          )}
        </div>

        {/* Loading state while fetching linked trip */}
        {tripIdParam && !linkedTrip && !planning && !done && (
          <div className="flex items-center gap-3 text-slate-400 py-8">
            <div className="w-5 h-5 border-2 border-blue-500 border-t-transparent rounded-full animate-spin" />
            <span className="text-sm">Loading trip details...</span>
          </div>
        )}

        {/* Manual input — only shown when no trip_id */}
        {!tripIdParam && !planning && !done && (
          <div className="space-y-4">
            <div className="bg-slate-900 border border-slate-700 rounded-2xl p-6">
              <label className="block text-sm font-medium text-slate-300 mb-3">
                Describe your dream trip
              </label>
              <textarea
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="e.g. 7-day trip to Japan in October, budget ₹2 lakh. Love anime, hiking, street food. Solo traveller."
                className="w-full bg-slate-800 border border-slate-600 rounded-xl px-4 py-3 text-white placeholder-slate-500 resize-none h-32 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              {error && (
                <p className="mt-2 text-red-400 text-sm">{error}</p>
              )}
            </div>

            <div className="flex gap-3">
              <button
                onClick={startPlan}
                disabled={!query.trim()}
                className="flex-1 py-3 rounded-xl font-semibold bg-gradient-to-r from-blue-500 to-violet-500 hover:from-blue-600 hover:to-violet-600 disabled:opacity-40 disabled:cursor-not-allowed transition-all"
              >
                Generate Plan with 12 AI Agents
              </button>
              <button
                onClick={() => router.push("/chat")}
                className="px-5 py-3 rounded-xl border border-slate-600 text-slate-300 hover:border-slate-400 hover:text-white transition-all text-sm"
              >
                Open Chat
              </button>
            </div>
          </div>
        )}

        {/* Agent progress grid */}
        {(planning || done) && (
          <div className="space-y-6">
            {/* Progress bar */}
            <div className="bg-slate-900 border border-slate-700 rounded-2xl p-5">
              <div className="flex justify-between items-center mb-3">
                <div>
                  <p className="font-semibold">
                    {done
                      ? "Plan generated!"
                      : currentAgent
                      ? `Running: ${AGENTS.find((a) => a.key === currentAgent)?.label ?? currentAgent}`
                      : "Starting..."}
                  </p>
                  <p className="text-sm text-slate-400 mt-0.5">
                    {completedCount} / {AGENTS.length} agents complete
                  </p>
                </div>
                {done && (
                  <span className="text-green-400 text-2xl">✓</span>
                )}
              </div>
              <div className="w-full bg-slate-800 rounded-full h-2">
                <div
                  className="h-2 rounded-full bg-gradient-to-r from-blue-500 to-violet-500 transition-all duration-500"
                  style={{ width: `${(completedCount / AGENTS.length) * 100}%` }}
                />
              </div>
            </div>

            {/* Agent grid */}
            <div className="grid grid-cols-3 sm:grid-cols-4 gap-3">
              {AGENTS.map(({ key, label, icon }) => {
                const status = agentStatus[key] ?? "pending";
                return (
                  <div
                    key={key}
                    className={`rounded-xl p-3 border text-center transition-all duration-300 ${
                      status === "done"
                        ? "bg-green-950/40 border-green-600/50 text-green-300"
                        : status === "running"
                        ? "bg-blue-950/60 border-blue-500/70 text-blue-200 animate-pulse"
                        : "bg-slate-900 border-slate-700 text-slate-500"
                    }`}
                  >
                    <div className="text-xl mb-1">{icon}</div>
                    <div className="text-xs font-medium truncate">{label}</div>
                    <div className="text-xs mt-1 opacity-70">
                      {status === "done" ? "Done" : status === "running" ? "Running..." : "Waiting"}
                    </div>
                  </div>
                );
              })}
            </div>

            {/* Result summary */}
            {done && result && (
              <div className="space-y-4">
                {/* DEBUG — remove after confirming data structure */}
                <details className="bg-slate-950 border border-slate-700 rounded-xl p-3 text-xs">
                  <summary className="cursor-pointer text-slate-400">🔍 Debug: raw result keys</summary>
                  <pre className="mt-2 text-slate-300 overflow-auto max-h-48">{JSON.stringify(Object.fromEntries(Object.entries(result).map(([k,v]) => [k, Array.isArray(v) ? `[${(v as unknown[]).length} items]` : typeof v === 'object' && v ? Object.keys(v as object) : v])), null, 2)}</pre>
                </details>
                <ResultCard
                  title="Your Trip Overview"
                  items={[
                    result.destination ? `Destination: ${result.destination}` : null,
                    result.duration_days ? `Duration: ${result.duration_days} days` : null,
                    result.budget_inr ? `Budget: ₹${Number(result.budget_inr).toLocaleString("en-IN")}` : null,
                    result.travel_style ? `Style: ${result.travel_style}` : null,
                  ].filter(Boolean) as string[]}
                />

                {!!result.destination_info && !!(result.destination_info as Record<string,unknown>).overview && (
                  <InfoCard title="📍 Destination Overview">
                    <p className="text-sm text-slate-300 mb-3">{String((result.destination_info as Record<string,unknown>).overview)}</p>
                    {Array.isArray((result.destination_info as Record<string,unknown>).must_see) && (
                      <div className="mb-2">
                        <p className="text-xs font-semibold text-blue-400 mb-1">Must See</p>
                        <div className="flex flex-wrap gap-1">
                          {((result.destination_info as Record<string,unknown[]>).must_see).map((p,i) => (
                            <span key={i} className="text-xs bg-slate-800 border border-slate-600 rounded px-2 py-0.5">{String(p)}</span>
                          ))}
                        </div>
                      </div>
                    )}
                    {Array.isArray((result.destination_info as Record<string,unknown>).best_areas_to_stay) && (
                      <div>
                        <p className="text-xs font-semibold text-blue-400 mb-1">Best Areas to Stay</p>
                        <div className="flex flex-wrap gap-1">
                          {((result.destination_info as Record<string,unknown[]>).best_areas_to_stay).map((a,i) => (
                            <span key={i} className="text-xs bg-blue-900/40 border border-blue-700/50 text-blue-300 rounded px-2 py-0.5">{String(a)}</span>
                          ))}
                        </div>
                      </div>
                    )}
                  </InfoCard>
                )}

                {!!result.weather_info && !!(result.weather_info as Record<string,unknown>).weather_summary && (
                  <InfoCard title="🌤️ Weather & Climate">
                    <div className="grid grid-cols-2 gap-3 mb-3">
                      <Stat label="Season" value={String((result.weather_info as Record<string,unknown>).season ?? "—")} />
                      <Stat label="Temperature" value={String((result.weather_info as Record<string,unknown>).temperature_range ?? "—")} />
                      <Stat label="Rainfall" value={String((result.weather_info as Record<string,unknown>).rainfall ?? "—")} />
                      <Stat label="Best Time" value={String((result.weather_info as Record<string,unknown>).best_time_of_day ?? "—")} />
                    </div>
                    <p className="text-sm text-slate-300">{String((result.weather_info as Record<string,unknown>).weather_summary)}</p>
                    {Array.isArray((result.weather_info as Record<string,unknown>).clothing_advice) && (
                      <div className="mt-2 flex flex-wrap gap-1">
                        {((result.weather_info as Record<string,unknown[]>).clothing_advice).map((c,i) => (
                          <span key={i} className="text-xs bg-slate-800 border border-slate-600 rounded px-2 py-0.5">{String(c)}</span>
                        ))}
                      </div>
                    )}
                  </InfoCard>
                )}

                {Array.isArray(result.flight_options) && (result.flight_options as unknown[]).length > 0 && (
                  <InfoCard title="✈️ Flight Options">
                    <div className="space-y-3">
                      {(result.flight_options as Record<string,unknown>[]).map((f, i) => (
                        <div key={i} className="bg-slate-800 rounded-xl p-3 flex items-start justify-between gap-2">
                          <div>
                            <p className="font-semibold text-sm">{String(f.airline ?? "Airline")}</p>
                            <p className="text-xs text-slate-400">{String(f.type ?? "")} · {String(f.duration_hours ?? "?")} hrs</p>
                            {!!f.booking_tip && <p className="text-xs text-blue-400 mt-1">{String(f.booking_tip)}</p>}
                          </div>
                          <div className="text-right shrink-0">
                            <p className="font-bold text-green-400">₹{Number(f.estimated_price_inr ?? 0).toLocaleString("en-IN")}</p>
                            <p className="text-xs text-slate-500">per person</p>
                          </div>
                        </div>
                      ))}
                    </div>
                  </InfoCard>
                )}

                {Array.isArray(result.hotel_options) && (result.hotel_options as unknown[]).length > 0 ? (
                  <InfoCard title="🏨 Hotel Recommendations">
                    <div className="space-y-3">
                      {(result.hotel_options as Record<string,unknown>[]).map((h, i) => (
                        <div key={i} className="bg-slate-800 rounded-xl p-3">
                          <div className="flex items-start justify-between gap-2">
                            <div>
                              <p className="font-semibold text-sm">{String(h.name ?? "Hotel")}</p>
                              <p className="text-xs text-slate-400">{String(h.location ?? "")} · {String(h.type ?? "")}</p>
                            </div>
                            <div className="text-right shrink-0">
                              <p className="font-bold text-green-400">₹{Number(h.estimated_price_per_night_inr ?? 0).toLocaleString("en-IN")}</p>
                              <p className="text-xs text-slate-500">/ night</p>
                            </div>
                          </div>
                          {!!h.rating && <p className="text-xs text-yellow-400 mt-1">★ {String(h.rating)} · {String(h.best_for ?? "")}</p>}
                        </div>
                      ))}
                    </div>
                  </InfoCard>
                ) : null}

                {Array.isArray(result.activities) && (result.activities as unknown[]).length > 0 && (
                  <InfoCard title="🎯 Activities & Experiences">
                    <div className="space-y-3">
                      {(result.activities as Record<string,unknown>[]).slice(0, 6).map((a, i) => (
                        <div key={i} className="bg-slate-800 rounded-xl p-3">
                          <div className="flex items-start justify-between gap-2">
                            <div>
                              <p className="font-semibold text-sm">{String(a.title ?? a.name ?? "Activity")}</p>
                              <p className="text-xs text-slate-400">{String(a.location ?? "")} · {String(a.duration_hours ?? "?")} hrs · {String(a.best_time ?? "anytime")}</p>
                              {!!a.description && <p className="text-xs text-slate-300 mt-1">{String(a.description).slice(0, 100)}</p>}
                            </div>
                            <div className="text-right shrink-0">
                              <p className="text-xs text-green-400">{Number(a.estimated_cost_inr ?? 0) === 0 ? "Free" : `₹${Number(a.estimated_cost_inr).toLocaleString("en-IN")}`}</p>
                            </div>
                          </div>
                          {!!a.insider_tip && <p className="text-xs text-blue-400 mt-1">Tip: {String(a.insider_tip)}</p>}
                        </div>
                      ))}
                    </div>
                  </InfoCard>
                )}

                {Array.isArray(result.restaurants) && (result.restaurants as unknown[]).length > 0 ? (
                  <InfoCard title="🍜 Where to Eat">
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      {(result.restaurants as Record<string,unknown>[]).slice(0, 4).map((r, i) => (
                        <div key={i} className="bg-slate-800 rounded-xl p-3">
                          <p className="font-semibold text-sm">{String(r.name ?? "Restaurant")}</p>
                          <p className="text-xs text-slate-400">{String(r.cuisine ?? "")} · {String(r.type ?? "")}</p>
                          <p className="text-xs text-slate-400">{String(r.location ?? "")}</p>
                          {!!r.must_try_dish && <p className="text-xs text-orange-400 mt-1">Try: {String(r.must_try_dish)}</p>}
                          <p className="text-xs text-green-400 mt-1">~₹{Number(r.estimated_cost_per_person_inr ?? 0).toLocaleString("en-IN")}/person</p>
                        </div>
                      ))}
                    </div>
                  </InfoCard>
                ) : null}

                {!!result.budget_breakdown && !!(result.budget_breakdown as Record<string,unknown>).breakdown && (
                  <InfoCard title="💰 Budget Breakdown">
                    <div className="grid grid-cols-2 gap-2 mb-3">
                      {Object.entries((result.budget_breakdown as {breakdown:Record<string,number>}).breakdown)
                        .filter(([k, v]) => k !== "total" && Number(v) > 0)
                        .map(([k, v]) => (
                          <div key={k} className="flex justify-between bg-slate-800 rounded-lg px-3 py-2">
                            <span className="text-xs text-slate-400 capitalize">{k.replace(/_/g, " ")}</span>
                            <span className="text-xs font-semibold text-white">₹{Number(v).toLocaleString("en-IN")}</span>
                          </div>
                        ))}
                    </div>
                    {!!(result.budget_breakdown as Record<string,unknown>).per_person_total && (
                      <div className="bg-blue-900/40 border border-blue-700/50 rounded-xl px-4 py-3 flex justify-between items-center">
                        <span className="font-semibold text-blue-300">Total per person</span>
                        <span className="font-bold text-xl text-white">₹{Number((result.budget_breakdown as Record<string,unknown>).per_person_total).toLocaleString("en-IN")}</span>
                      </div>
                    )}
                    {Array.isArray((result.budget_breakdown as Record<string,unknown>).saving_tips) && (
                      <div className="mt-3">
                        <p className="text-xs font-semibold text-green-400 mb-1">Saving Tips</p>
                        {((result.budget_breakdown as Record<string,unknown[]>).saving_tips).map((t,i) => (
                          <p key={i} className="text-xs text-slate-300">• {String(t)}</p>
                        ))}
                      </div>
                    )}
                  </InfoCard>
                )}

                {Array.isArray((result.itinerary as {days?:unknown[]})?.days) && (
                  <InfoCard title="📅 Day-by-Day Itinerary">
                    {((result.itinerary as {days:Array<{day:number;theme?:string;summary?:string;title?:string;morning?:unknown[];afternoon?:unknown[];evening?:unknown[];accommodation?:string;estimated_daily_cost_inr?:number}>}).days).map((d) => (
                      <div key={d.day} className="mb-4 last:mb-0">
                        <p className="font-semibold text-blue-300 mb-2">Day {d.day}: {d.theme ?? d.summary ?? d.title ?? "—"}</p>
                        {[["Morning", d.morning], ["Afternoon", d.afternoon], ["Evening", d.evening]].map(([slot, items]) =>
                          Array.isArray(items) && (items as unknown[]).length > 0 ? (
                            <div key={String(slot)} className="ml-3 mb-2">
                              <p className="text-xs text-slate-500 font-semibold mb-1">{String(slot)}</p>
                              {(items as Record<string,unknown>[]).map((act, j) => (
                                <div key={j} className="text-sm text-slate-300 mb-1">
                                  <span className="text-white">{String(act.time ?? "")} {String(act.title ?? "")}</span>
                                  {!!act.location && <span className="text-slate-500"> · {String(act.location)}</span>}
                                </div>
                              ))}
                            </div>
                          ) : null
                        )}
                        {d.accommodation && <p className="text-xs text-blue-400 ml-3">Stay: {d.accommodation}</p>}
                        {d.estimated_daily_cost_inr && <p className="text-xs text-green-400 ml-3 mt-1">Daily cost: ₹{Number(d.estimated_daily_cost_inr).toLocaleString("en-IN")}</p>}
                      </div>
                    ))}
                  </InfoCard>
                )}

                {!!result.visa_info && !!(result.visa_info as Record<string,unknown>).visa_type && (
                  <InfoCard title="🛂 Visa Information">
                    <div className="grid grid-cols-2 gap-2 mb-2">
                      <Stat label="Visa Type" value={String((result.visa_info as Record<string,unknown>).visa_type ?? "—")} />
                      <Stat label="Duration" value={String((result.visa_info as Record<string,unknown>).duration_allowed ?? "—")} />
                      <Stat label="Cost" value={`₹${Number((result.visa_info as Record<string,unknown>).estimated_cost_inr ?? 0).toLocaleString("en-IN")}`} />
                      <Stat label="Processing" value={String((result.visa_info as Record<string,unknown>).processing_time ?? "—")} />
                    </div>
                    {Array.isArray((result.visa_info as Record<string,unknown>).tips) && (
                      <div>
                        {((result.visa_info as Record<string,unknown[]>).tips).map((t,i) => (
                          <p key={i} className="text-xs text-slate-300">• {String(t)}</p>
                        ))}
                      </div>
                    )}
                  </InfoCard>
                )}

                {!!result.local_guide && !!(result.local_guide as Record<string,unknown>).transport && (
                  <InfoCard title="🗺️ Local Guide">
                    <div className="space-y-3">
                      <div>
                        <p className="text-xs font-semibold text-blue-400 mb-1">Getting Around</p>
                        <p className="text-xs text-slate-300">{String(((result.local_guide as Record<string,Record<string,unknown>>).transport).getting_around ?? "")}</p>
                      </div>
                      {Array.isArray((result.local_guide as Record<string,unknown>).cultural_etiquette) && (
                        <div>
                          <p className="text-xs font-semibold text-blue-400 mb-1">Cultural Tips</p>
                          {((result.local_guide as Record<string,unknown[]>).cultural_etiquette).map((e,i) => (
                            <p key={i} className="text-xs text-slate-300">• {String(e)}</p>
                          ))}
                        </div>
                      )}
                      {!!(result.local_guide as Record<string,Record<string,unknown>>).emergency_numbers && (
                        <div>
                          <p className="text-xs font-semibold text-red-400 mb-1">Emergency Numbers</p>
                          {Object.entries((result.local_guide as Record<string,Record<string,unknown>>).emergency_numbers).map(([k,v]) => (
                            <p key={k} className="text-xs text-slate-300 capitalize">{k}: <span className="text-white font-semibold">{String(v)}</span></p>
                          ))}
                        </div>
                      )}
                    </div>
                  </InfoCard>
                )}

                {Array.isArray(result.packing_list) && (result.packing_list as string[]).length > 0 && (
                  <InfoCard title="🧳 Packing Checklist">
                    <div className="grid grid-cols-2 gap-1">
                      {(result.packing_list as string[]).map((item, i) => (
                        <p key={i} className="text-xs text-slate-300">☐ {item}</p>
                      ))}
                    </div>
                  </InfoCard>
                )}

                <div className="bg-slate-900 border border-slate-700 rounded-2xl p-5">
                  <h3 className="font-semibold text-slate-200 mb-4">Export Your Plan</h3>
                  <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-4">
                    <ExportButton
                      label="Download PDF"
                      icon="📄"
                      state={pdfState}
                      doneLabel="Downloaded!"
                      onClick={handlePdfExport}
                    />
                    <ExportButton
                      label="Add to Calendar"
                      icon="📅"
                      state={calState}
                      doneLabel="Saved!"
                      onClick={handleCalExport}
                    />
                    <ExportButton
                      label="Email Plan"
                      icon="📧"
                      state={emailState}
                      doneLabel="Sent!"
                      onClick={() => setShowEmailInput(!showEmailInput)}
                    />
                  </div>
                  {showEmailInput && (
                    <div className="flex gap-2">
                      <input
                        type="email"
                        value={emailInput}
                        onChange={(e) => setEmailInput(e.target.value)}
                        placeholder="your@email.com"
                        className="flex-1 bg-slate-800 border border-slate-600 rounded-lg px-3 py-2 text-sm text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500"
                      />
                      <button
                        onClick={handleEmailExport}
                        disabled={!emailInput.includes("@") || emailState === "loading"}
                        className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-40 text-sm font-medium transition-all"
                      >
                        {emailState === "loading" ? "Sending..." : "Send"}
                      </button>
                    </div>
                  )}
                </div>

                <div className="flex gap-3">
                  <button
                    onClick={() => { setDone(false); setPlanning(false); setQuery(""); }}
                    className="flex-1 py-3 rounded-xl border border-slate-600 text-slate-300 hover:border-slate-400 hover:text-white transition-all"
                  >
                    Plan Another Trip
                  </button>
                  <button
                    onClick={() => router.push("/chat")}
                    className="flex-1 py-3 rounded-xl bg-gradient-to-r from-blue-500 to-violet-500 font-semibold hover:from-blue-600 hover:to-violet-600 transition-all"
                  >
                    Chat & Refine Plan
                  </button>
                </div>
              </div>
            )}

            {error && (
              <div className="bg-red-950/40 border border-red-600/50 rounded-xl p-4 text-red-300">
                <p className="font-medium">Error</p>
                <p className="text-sm mt-1">{error}</p>
                <button
                  onClick={() => { setDone(false); setPlanning(false); setError(null); }}
                  className="mt-3 text-sm underline hover:no-underline"
                >
                  Try again
                </button>
              </div>
            )}
          </div>
        )}
      </div>
    </AppLayout>
  );
}

function ResultCard({ title, items }: { title: string; items: string[] }) {
  return (
    <div className="bg-slate-900 border border-slate-700 rounded-2xl p-5">
      <h3 className="font-semibold text-slate-200 mb-3">{title}</h3>
      <ul className="space-y-1.5">
        {items.map((item, i) => (
          <li key={i} className="text-sm text-slate-300 flex gap-2">
            <span className="text-blue-400 mt-0.5">-</span>
            <span>{item}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function InfoCard({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="bg-slate-900 border border-slate-700 rounded-2xl p-5">
      <h3 className="font-semibold text-slate-200 mb-4">{title}</h3>
      {children}
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="bg-slate-800 rounded-lg px-3 py-2">
      <p className="text-xs text-slate-500">{label}</p>
      <p className="text-sm font-semibold text-white">{value}</p>
    </div>
  );
}

function ExportButton({
  label,
  icon,
  state,
  doneLabel,
  onClick,
}: {
  label: string;
  icon: string;
  state: ExportState;
  doneLabel: string;
  onClick: () => void;
}) {
  const isLoading = state === "loading";
  const isDone = state === "done";
  const isError = state === "error";

  return (
    <button
      onClick={onClick}
      disabled={isLoading}
      className={`flex items-center justify-center gap-2 py-2.5 px-4 rounded-xl border text-sm font-medium transition-all ${
        isDone
          ? "bg-green-950/40 border-green-600/50 text-green-300"
          : isError
          ? "bg-red-950/40 border-red-600/50 text-red-300"
          : isLoading
          ? "border-slate-600 text-slate-400 animate-pulse cursor-wait"
          : "border-slate-600 text-slate-300 hover:border-blue-500/60 hover:text-white"
      }`}
    >
      <span>{icon}</span>
      <span>
        {isLoading ? "Working..." : isDone ? doneLabel : isError ? "Failed – retry" : label}
      </span>
    </button>
  );
}
