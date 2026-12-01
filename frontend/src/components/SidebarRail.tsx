import { ArrowRightLeft, Box, CheckCircle2, History, RotateCcw } from "lucide-react";
import type { HistoryItem, PresetProduct } from "../types";

interface SidebarRailProps {
  presets: PresetProduct[];
  activePresetId: string | null;
  history: HistoryItem[];
  diffBaselineId: string | null;
  onSelectPreset: (preset: PresetProduct) => void;
  onRestoreHistory: (item: HistoryItem) => void;
  onToggleDiffBaseline: (item: HistoryItem) => void;
}

export function SidebarRail({
  presets,
  activePresetId,
  history,
  diffBaselineId,
  onSelectPreset,
  onRestoreHistory,
  onToggleDiffBaseline,
}: SidebarRailProps) {
  return (
    <aside className="space-y-4">
      {/* Catalog Presets */}
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center justify-between">
          <h2 className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
            <Box className="h-3.5 w-3.5 text-indigo-500" /> Sample Catalog SKUs
          </h2>
          <span className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-medium text-slate-500 dark:bg-slate-800 dark:text-slate-400">
            Test Split
          </span>
        </div>

        <div className="mt-3 space-y-1.5">
          {presets.map((preset) => {
            const isActive = activePresetId === preset.id;
            const sub = [preset.payload.brand, preset.payload.part_number || preset.payload.model_number]
              .filter(Boolean)
              .join(" · ");
            return (
              <button
                key={preset.id}
                type="button"
                onClick={() => onSelectPreset(preset)}
                className={`w-full cursor-pointer rounded-xl border px-3 py-2 text-left transition ${
                  isActive
                    ? "border-indigo-500 bg-indigo-50/70 dark:border-indigo-500 dark:bg-indigo-950/40"
                    : "border-slate-100 bg-slate-50/60 hover:border-slate-300 hover:bg-white dark:border-slate-800 dark:bg-slate-800/40 dark:hover:border-slate-700"
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span
                    className={`truncate text-xs font-semibold ${
                      isActive
                        ? "text-indigo-700 dark:text-indigo-300"
                        : "text-slate-800 dark:text-slate-100"
                    }`}
                  >
                    {preset.label}
                  </span>
                  {isActive && (
                    <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-indigo-600 dark:text-indigo-400" />
                  )}
                </div>
                {sub && (
                  <p className="mt-0.5 truncate text-[11px] text-slate-500 dark:text-slate-400">
                    {sub}
                  </p>
                )}
              </button>
            );
          })}
        </div>
      </div>

      {/* Session Runs */}
      <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center justify-between">
          <h2 className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
            <History className="h-3.5 w-3.5" /> Session Runs ({history.length})
          </h2>
        </div>

        {history.length === 0 ? (
          <p className="mt-3 text-xs text-slate-400">
            Generated runs appear here so you can restore or diff outputs across temperatures.
          </p>
        ) : (
          <div className="mt-3 space-y-2">
            {history.map((item) => {
              const isBaseline = diffBaselineId === item.id;
              return (
                <div
                  key={item.id}
                  className={`rounded-xl border p-2.5 text-xs transition ${
                    isBaseline
                      ? "border-indigo-400 bg-indigo-50/60 dark:border-indigo-700 dark:bg-indigo-950/30"
                      : "border-slate-100 bg-slate-50/70 dark:border-slate-800 dark:bg-slate-800/40"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="truncate font-medium text-slate-800 dark:text-slate-200">
                      {item.title}
                    </span>
                    <span
                      className={`shrink-0 rounded px-1.5 py-0.5 text-[10px] font-semibold ${
                        item.metrics.grounding_passed
                          ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300"
                          : "bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300"
                      }`}
                    >
                      {Math.round(item.metrics.num_ground * 100)}% Num
                    </span>
                  </div>
                  <p className="mt-1 line-clamp-2 text-[11px] text-slate-500 dark:text-slate-400">
                    {item.description}
                  </p>
                  <div className="mt-2 flex items-center justify-between text-[11px]">
                    <span className="text-slate-400">
                      T={item.temperature.toFixed(1)} · {item.metrics.n_words}w
                    </span>
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => onToggleDiffBaseline(item)}
                        className={`inline-flex cursor-pointer items-center gap-1 rounded px-1.5 py-0.5 font-medium ${
                          isBaseline
                            ? "bg-indigo-600 text-white"
                            : "bg-white text-slate-600 hover:bg-slate-100 dark:bg-slate-900 dark:text-slate-300"
                        }`}
                      >
                        <ArrowRightLeft className="h-3 w-3" /> {isBaseline ? "Diffing" : "Diff"}
                      </button>
                      <button
                        type="button"
                        onClick={() => onRestoreHistory(item)}
                        className="inline-flex cursor-pointer items-center gap-1 rounded bg-white px-1.5 py-0.5 font-medium text-slate-600 hover:bg-slate-100 dark:bg-slate-900 dark:text-slate-300"
                      >
                        <RotateCcw className="h-3 w-3" /> Load
                      </button>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </aside>
  );
}
