import { ArrowRightLeft, History, RotateCcw } from "lucide-react";
import { useState } from "react";
import type { HistoryItem } from "../types";

interface HistoryPanelProps {
  items: HistoryItem[];
  onRestore: (item: HistoryItem) => void;
}

export function HistoryPanel({ items, onRestore }: HistoryPanelProps) {
  const [compareIds, setCompareIds] = useState<string[]>([]);

  if (items.length === 0) return null;

  const toggleCompare = (id: string) => {
    setCompareIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev.slice(-1), id]
    );
  };

  const compared = items.filter((i) => compareIds.includes(i.id));

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-4 shadow-xs dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-center justify-between">
        <h3 className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
          <History className="h-3.5 w-3.5" /> Session Runs ({items.length})
        </h3>
        {items.length >= 2 && (
          <span className="text-[11px] text-slate-400">
            Select 2 runs to compare side-by-side
          </span>
        )}
      </div>

      <div className="mt-2.5 space-y-2">
        {items.map((item) => {
          const isSelected = compareIds.includes(item.id);
          return (
            <div
              key={item.id}
              className={`rounded-xl border p-3 text-xs transition ${
                isSelected
                  ? "border-indigo-300 bg-indigo-50/60 dark:border-indigo-700 dark:bg-indigo-950/30"
                  : "border-slate-100 bg-slate-50/80 dark:border-slate-800 dark:bg-slate-800/50"
              }`}
            >
              <div className="flex items-center justify-between gap-2 font-medium text-slate-700 dark:text-slate-200">
                <span className="truncate">{item.title}</span>
                <div className="flex shrink-0 items-center gap-2 text-[11px] text-slate-500 dark:text-slate-400">
                  <span>
                    T={item.temperature.toFixed(1)} · Num {Math.round(item.metrics.num_ground * 100)}%
                  </span>
                  {items.length >= 2 && (
                    <button
                      type="button"
                      onClick={() => toggleCompare(item.id)}
                      className={`inline-flex cursor-pointer items-center gap-1 rounded px-1.5 py-0.5 font-medium ${
                        isSelected
                          ? "bg-indigo-600 text-white"
                          : "bg-white text-slate-600 hover:bg-slate-100 dark:bg-slate-900 dark:text-slate-300"
                      }`}
                    >
                      <ArrowRightLeft className="h-3 w-3" /> Compare
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => onRestore(item)}
                    className="inline-flex cursor-pointer items-center gap-1 rounded bg-white px-1.5 py-0.5 font-medium text-slate-600 hover:bg-slate-100 dark:bg-slate-900 dark:text-slate-300"
                  >
                    <RotateCcw className="h-3 w-3" /> Load
                  </button>
                </div>
              </div>
              <p className="mt-1 line-clamp-2 text-slate-600 dark:text-slate-300">
                {item.description}
              </p>
            </div>
          );
        })}
      </div>

      {compared.length === 2 && (
        <div className="mt-3 grid gap-3 border-t border-slate-100 pt-3 sm:grid-cols-2 dark:border-slate-800">
          {compared.map((c) => (
            <div
              key={c.id}
              className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-3 text-xs dark:border-indigo-800 dark:bg-indigo-950/30"
            >
              <div className="flex items-center justify-between font-semibold text-indigo-700 dark:text-indigo-300">
                <span>Temp {c.temperature.toFixed(1)}</span>
                <span>
                  Num {Math.round(c.metrics.num_ground * 100)}% · Word{" "}
                  {Math.round(c.metrics.word_ground * 100)}% · {c.metrics.n_words}w
                </span>
              </div>
              <p className="mt-1.5 leading-relaxed text-slate-700 dark:text-slate-200">
                {c.description}
              </p>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
