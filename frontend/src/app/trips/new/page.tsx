"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { AppLayout } from "@/components/layout/AppLayout";
import { tripsApi, TRAVEL_STYLES, INTERESTS } from "@/lib/trips";
import { parseApiError } from "@/lib/auth";

export default function NewTripPage() {
  const router = useRouter();
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [form, setForm] = useState({
    title: "",
    destination: "",
    start_date: "",
    end_date: "",
    budget_total: "100000",
    travel_style: "",
    group_size: "1",
    notes: "",
    interests: [] as string[],
  });

  function toggle(interest: string) {
    setForm((f) => ({
      ...f,
      interests: f.interests.includes(interest)
        ? f.interests.filter((i) => i !== interest)
        : [...f.interests, interest],
    }));
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!form.destination.trim()) { setError("Destination is required"); return; }
    setSaving(true);
    setError(null);
    try {
      const trip = await tripsApi.create({
        title: form.title.trim() || form.destination.trim(),
        destination: form.destination.trim(),
        start_date: form.start_date || undefined,
        end_date: form.end_date || undefined,
        budget_total: Number(form.budget_total) || undefined,
        travel_style: form.travel_style || undefined,
        group_size: Number(form.group_size) || 1,
        notes: form.notes || undefined,
        interests: form.interests,
      });
      router.push(`/trips/${trip.id}`);
    } catch (err) {
      setError(parseApiError(err));
      setSaving(false);
    }
  }

  return (
    <AppLayout>
      <div className="max-w-2xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <button onClick={() => router.back()} className="text-slate-400 hover:text-white text-sm mb-4 flex items-center gap-1">
            ← Back
          </button>
          <h1 className="text-2xl font-bold text-white">Plan a New Trip</h1>
          <p className="text-slate-400 text-sm mt-1">Fill in the basics — the AI will handle the rest.</p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Destination */}
          <div className="bg-slate-900 border border-slate-700 rounded-2xl p-6 space-y-5">
            <h2 className="font-semibold text-slate-200">Where & When</h2>

            <div>
              <label className="block text-sm text-slate-400 mb-1.5">Trip name *</label>
              <input
                type="text"
                value={form.title}
                onChange={(e) => setForm({ ...form, title: e.target.value })}
                placeholder="e.g. Summer Japan Adventure"
                className="w-full bg-slate-800 border border-slate-600 rounded-xl px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
              />
            </div>

            <div>
              <label className="block text-sm text-slate-400 mb-1.5">Destination *</label>
              <input
                type="text"
                value={form.destination}
                onChange={(e) => setForm({ ...form, destination: e.target.value })}
                placeholder="e.g. Tokyo, Japan"
                className="w-full bg-slate-800 border border-slate-600 rounded-xl px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
              />
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm text-slate-400 mb-1.5">Start date</label>
                <input
                  type="date"
                  value={form.start_date}
                  onChange={(e) => setForm({ ...form, start_date: e.target.value })}
                  className="w-full bg-slate-800 border border-slate-600 rounded-xl px-4 py-2.5 text-white focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm text-slate-400 mb-1.5">End date</label>
                <input
                  type="date"
                  value={form.end_date}
                  onChange={(e) => setForm({ ...form, end_date: e.target.value })}
                  className="w-full bg-slate-800 border border-slate-600 rounded-xl px-4 py-2.5 text-white focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
                />
              </div>
            </div>
          </div>

          {/* Budget & Style */}
          <div className="bg-slate-900 border border-slate-700 rounded-2xl p-6 space-y-5">
            <h2 className="font-semibold text-slate-200">Budget & Style</h2>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm text-slate-400 mb-1.5">Budget (₹)</label>
                <input
                  type="number"
                  value={form.budget_total}
                  onChange={(e) => setForm({ ...form, budget_total: e.target.value })}
                  min="0"
                  step="1000"
                  className="w-full bg-slate-800 border border-slate-600 rounded-xl px-4 py-2.5 text-white focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
                />
              </div>
              <div>
                <label className="block text-sm text-slate-400 mb-1.5">Group size</label>
                <input
                  type="number"
                  value={form.group_size}
                  onChange={(e) => setForm({ ...form, group_size: e.target.value })}
                  min="1"
                  max="50"
                  className="w-full bg-slate-800 border border-slate-600 rounded-xl px-4 py-2.5 text-white focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm text-slate-400 mb-2">Travel style</label>
              <div className="flex flex-wrap gap-2">
                {TRAVEL_STYLES.map((style) => (
                  <button
                    key={style}
                    type="button"
                    onClick={() => setForm({ ...form, travel_style: style })}
                    className={`px-3 py-1.5 rounded-full text-xs font-medium transition-colors capitalize ${
                      form.travel_style === style
                        ? "bg-blue-600 text-white"
                        : "bg-slate-800 text-slate-400 hover:bg-slate-700"
                    }`}
                  >
                    {style}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Interests */}
          <div className="bg-slate-900 border border-slate-700 rounded-2xl p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-semibold text-slate-200">Interests</h2>
              <span className="text-xs text-slate-500">{form.interests.length} selected</span>
            </div>
            <div className="flex flex-wrap gap-2">
              {INTERESTS.map((interest) => (
                <button
                  key={interest}
                  type="button"
                  onClick={() => toggle(interest)}
                  className={`px-3 py-1.5 rounded-full text-xs font-medium transition-colors ${
                    form.interests.includes(interest)
                      ? "bg-violet-600 text-white"
                      : "bg-slate-800 text-slate-400 hover:bg-slate-700"
                  }`}
                >
                  {interest}
                </button>
              ))}
            </div>
          </div>

          {/* Notes */}
          <div className="bg-slate-900 border border-slate-700 rounded-2xl p-6">
            <label className="block text-sm text-slate-400 mb-1.5">Notes (optional)</label>
            <textarea
              value={form.notes}
              onChange={(e) => setForm({ ...form, notes: e.target.value })}
              placeholder="Any special requirements, must-see spots, dietary restrictions..."
              rows={3}
              className="w-full bg-slate-800 border border-slate-600 rounded-xl px-4 py-2.5 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm resize-none"
            />
          </div>

          {error && (
            <div className="bg-red-950/40 border border-red-600/40 rounded-xl p-3 text-red-300 text-sm">
              {error}
            </div>
          )}

          <div className="flex gap-3">
            <button
              type="button"
              onClick={() => router.back()}
              className="flex-1 py-3 rounded-xl border border-slate-600 text-slate-300 hover:border-slate-400 text-sm font-medium transition-all"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="flex-1 py-3 rounded-xl bg-blue-600 hover:bg-blue-700 disabled:opacity-50 text-white text-sm font-medium transition-all"
            >
              {saving ? "Creating…" : "Create Trip"}
            </button>
          </div>
        </form>
      </div>
    </AppLayout>
  );
}
