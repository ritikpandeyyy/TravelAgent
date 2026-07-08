"use client";

import {
  PieChart, Pie, Cell, Tooltip, ResponsiveContainer,
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Legend,
} from "recharts";

const COLORS = ["#3b82f6", "#8b5cf6", "#06b6d4", "#10b981", "#f59e0b", "#ef4444", "#ec4899"];

const SKIP = new Set(["tips", "notes", "saving_tips", "total", "total_cost", "currency"]);

function formatInr(value: number) {
  if (value >= 100000) return `₹${(value / 100000).toFixed(1)}L`;
  if (value >= 1000) return `₹${(value / 1000).toFixed(0)}K`;
  return `₹${value}`;
}

interface Props {
  budgetBreakdown: Record<string, unknown>;
  totalBudget?: number;
}

export function BudgetChart({ budgetBreakdown, totalBudget }: Props) {
  const entries = Object.entries(budgetBreakdown)
    .filter(([k, v]) => !SKIP.has(k) && typeof v === "number" && (v as number) > 0)
    .map(([key, value]) => ({
      name: key.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()),
      value: value as number,
    }))
    .sort((a, b) => b.value - a.value);

  const total = entries.reduce((s, e) => s + e.value, 0) || totalBudget || 0;

  if (entries.length === 0) {
    return (
      <div className="flex items-center justify-center h-48 text-slate-500 text-sm">
        No budget breakdown available yet. Generate an AI plan to see charts.
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Summary row */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {entries.slice(0, 4).map((e, i) => (
          <div key={e.name} className="bg-slate-800/60 rounded-xl p-3 border border-slate-700">
            <div className="flex items-center gap-2 mb-1">
              <div className="w-2.5 h-2.5 rounded-full" style={{ background: COLORS[i] }} />
              <span className="text-xs text-slate-400 truncate">{e.name}</span>
            </div>
            <p className="text-lg font-semibold text-white">{formatInr(e.value)}</p>
            <p className="text-xs text-slate-500 mt-0.5">
              {total > 0 ? `${((e.value / total) * 100).toFixed(0)}%` : ""}
            </p>
          </div>
        ))}
      </div>

      {/* Charts side by side */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
        {/* Pie chart */}
        <div>
          <p className="text-sm font-medium text-slate-400 mb-3">Spending Breakdown</p>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie
                data={entries}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                innerRadius={55}
                outerRadius={90}
                paddingAngle={2}
              >
                {entries.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} stroke="transparent" />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: "8px", color: "#f1f5f9" }}
                formatter={(v: number) => [formatInr(v), ""]}
              />
            </PieChart>
          </ResponsiveContainer>
          {/* Legend */}
          <div className="flex flex-wrap gap-x-3 gap-y-1 mt-2">
            {entries.map((e, i) => (
              <div key={e.name} className="flex items-center gap-1 text-xs text-slate-400">
                <span className="w-2 h-2 rounded-full inline-block" style={{ background: COLORS[i % COLORS.length] }} />
                {e.name}
              </div>
            ))}
          </div>
        </div>

        {/* Bar chart */}
        <div>
          <p className="text-sm font-medium text-slate-400 mb-3">Category Comparison</p>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={entries} layout="vertical" margin={{ left: 10, right: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#334155" horizontal={false} />
              <XAxis
                type="number"
                tickFormatter={formatInr}
                tick={{ fill: "#94a3b8", fontSize: 11 }}
                axisLine={{ stroke: "#334155" }}
              />
              <YAxis
                type="category"
                dataKey="name"
                tick={{ fill: "#94a3b8", fontSize: 11 }}
                axisLine={false}
                tickLine={false}
                width={90}
              />
              <Tooltip
                contentStyle={{ background: "#1e293b", border: "1px solid #334155", borderRadius: "8px", color: "#f1f5f9" }}
                formatter={(v: number) => [formatInr(v), ""]}
              />
              <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                {entries.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Total */}
      {total > 0 && (
        <div className="flex items-center justify-between pt-3 border-t border-slate-700">
          <span className="text-sm text-slate-400">Total estimated cost</span>
          <span className="text-xl font-bold text-white">{formatInr(total)}</span>
        </div>
      )}
    </div>
  );
}
