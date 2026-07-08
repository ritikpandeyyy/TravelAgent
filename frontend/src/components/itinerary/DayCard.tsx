"use client";

interface ActivityItem {
  time?: string;
  title?: string;
  description?: string;
  location?: string;
  duration?: string;
  cost_inr?: number;
  tip?: string;
}

interface DayData {
  day: number;
  theme?: string;
  title?: string;
  summary?: string;
  morning?: ActivityItem[] | string;
  afternoon?: ActivityItem[] | string;
  evening?: ActivityItem[] | string;
  accommodation?: string;
  meals?: { breakfast?: string; lunch?: string; dinner?: string };
  estimated_daily_cost_inr?: number;
  estimated_cost?: number;
}

const SLOTS = [
  { key: "morning" as const, label: "Morning", icon: "🌅" },
  { key: "afternoon" as const, label: "Afternoon", icon: "☀️" },
  { key: "evening" as const, label: "Evening", icon: "🌙" },
];

function ActivityCard({ item }: { item: ActivityItem }) {
  return (
    <div className="bg-slate-800/60 rounded-lg px-3 py-2.5 space-y-1 border border-slate-700/50">
      <div className="flex items-start justify-between gap-2">
        <p className="text-sm font-medium text-white leading-snug">
          {item.time && <span className="text-slate-400 font-normal mr-1.5">{item.time}</span>}
          {item.title}
        </p>
        {item.cost_inr != null && item.cost_inr > 0 && (
          <span className="text-xs text-emerald-400 whitespace-nowrap flex-shrink-0">
            ₹{item.cost_inr.toLocaleString("en-IN")}
          </span>
        )}
      </div>
      {item.description && (
        <p className="text-xs text-slate-400 leading-relaxed">{item.description}</p>
      )}
      <div className="flex flex-wrap gap-x-3 gap-y-0.5 text-xs text-slate-500">
        {item.location && <span>📍 {item.location}</span>}
        {item.duration && <span>⏱ {item.duration}</span>}
      </div>
      {item.tip && (
        <p className="text-xs text-amber-400/80 italic">💡 {item.tip}</p>
      )}
    </div>
  );
}

function SlotSection({
  label,
  icon,
  value,
}: {
  label: string;
  icon: string;
  value: ActivityItem[] | string | undefined;
}) {
  if (!value || (Array.isArray(value) && value.length === 0)) return null;

  return (
    <div className="space-y-1.5">
      <p className="text-xs font-semibold text-slate-400 flex items-center gap-1.5">
        <span>{icon}</span> {label}
      </p>
      {Array.isArray(value) ? (
        <div className="space-y-1.5">
          {value.map((item, i) => (
            <ActivityCard key={i} item={item} />
          ))}
        </div>
      ) : (
        <p className="text-sm text-slate-200 bg-slate-800/60 rounded-lg px-3 py-2.5 border border-slate-700/50">
          {value}
        </p>
      )}
    </div>
  );
}

export function DayCard({ day: d, defaultOpen = false }: { day: DayData; defaultOpen?: boolean }) {
  const title = d.theme ?? d.title ?? d.summary ?? `Day ${d.day}`;
  const dailyCost = d.estimated_daily_cost_inr ?? d.estimated_cost;

  return (
    <details open={defaultOpen} className="group">
      <summary className="flex items-center gap-3 p-4 cursor-pointer select-none list-none rounded-xl bg-slate-900 border border-slate-700 hover:border-slate-600 transition-colors">
        <div className="flex-shrink-0 w-9 h-9 rounded-full bg-gradient-to-br from-blue-500 to-violet-500 flex items-center justify-center text-sm font-bold text-white">
          {d.day}
        </div>
        <div className="flex-1 min-w-0">
          <p className="font-medium text-white truncate">{title}</p>
          {dailyCost != null && (
            <p className="text-xs text-slate-400 mt-0.5">
              Est. ₹{dailyCost.toLocaleString("en-IN")}
            </p>
          )}
        </div>
        <span className="text-slate-500 text-sm group-open:rotate-180 transition-transform">▾</span>
      </summary>

      <div className="mt-2 ml-4 sm:ml-12 space-y-3 pb-2">
        {SLOTS.map(({ key, label, icon }) => (
          <SlotSection key={key} label={label} icon={icon} value={d[key]} />
        ))}

        {d.meals && (
          <div className="space-y-1.5">
            <p className="text-xs font-semibold text-slate-400 flex items-center gap-1.5">
              <span>🍽</span> Meals
            </p>
            <div className="bg-slate-800/60 rounded-lg px-3 py-2.5 border border-slate-700/50 space-y-1 text-xs text-slate-300">
              {d.meals.breakfast && <p><span className="text-slate-500">Breakfast:</span> {d.meals.breakfast}</p>}
              {d.meals.lunch && <p><span className="text-slate-500">Lunch:</span> {d.meals.lunch}</p>}
              {d.meals.dinner && <p><span className="text-slate-500">Dinner:</span> {d.meals.dinner}</p>}
            </div>
          </div>
        )}

        {d.accommodation && (
          <div className="flex gap-3 bg-slate-800/60 rounded-lg px-3 py-2.5 border border-slate-700/50">
            <span className="text-base flex-shrink-0">🏨</span>
            <div>
              <p className="text-xs font-medium text-slate-400 mb-0.5">Stay</p>
              <p className="text-sm text-slate-200">{d.accommodation}</p>
            </div>
          </div>
        )}
      </div>
    </details>
  );
}
