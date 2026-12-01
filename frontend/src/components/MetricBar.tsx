export function MetricBar({
  label,
  value,
  hint,
  tone = "emerald",
}: {
  label: string;
  value: number;
  hint: string;
  tone?: "emerald" | "indigo" | "amber";
}) {
  const pct = Math.round(value * 100);
  const barColor =
    tone === "emerald"
      ? "bg-emerald-500"
      : tone === "amber"
      ? "bg-amber-500"
      : "bg-indigo-500";

  return (
    <div className="rounded-xl border border-slate-200 bg-slate-50/80 p-3 dark:border-slate-700 dark:bg-slate-800/60">
      <div className="flex items-center justify-between text-xs font-medium text-slate-600 dark:text-slate-300">
        <span>{label}</span>
        <span className="font-semibold text-slate-900 dark:text-white">{pct}%</span>
      </div>
      <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-700">
        <div
          className={`h-full rounded-full transition-all duration-500 ${barColor}`}
          style={{ width: `${Math.min(100, Math.max(0, pct))}%` }}
        />
      </div>
      <p className="mt-1.5 text-[11px] text-slate-500 dark:text-slate-400">{hint}</p>
    </div>
  );
}
