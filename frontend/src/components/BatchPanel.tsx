import { useState } from "react";
import {
  CheckCircle2,
  Download,
  FileSpreadsheet,
  Loader2,
  ShieldAlert,
  Upload,
} from "lucide-react";
import type { BatchRowResult } from "../types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

const SAMPLE_CSV = `title,brand,product_type,part_number,material,color,specs_text,features,description
"GE WE11M23 Heating Element Assembly for Electric Dryers","GE","Heating Elements","WE11M23","","","dimensions: 1.5 x 2.5 x 3.5 inches; weight: 1 pounds","Generates dryer heat|Includes heating element and housing",""
"LASCO 37-2201 Inline Ice Maker Filter Bracket, White","LASCO","Freezer Parts & Accessories","37-2201","Plastic","White","dimensions: 0.67 x 1.8 x 2.42 inches","Fits 2-Inch ice maker filters|Snaps easily into bracket","Best seller! 100% safe lifetime warranty. Fits 2-Inch filters."
"Filter Everything Range Aluminum Filter 11-3/4 x 12-7/8 x 3/32","Filter Everything","Range Hood Filters","","Aluminum","","dimensions: 11-3/4 x 12-7/8 x 3/32 inches","Compatible with GE WB02X10651|Sold as a 1-Pack",""`;

function escapeCsv(val: string | number | boolean): string {
  const s = String(val ?? "");
  return `"${s.replace(/"/g, '""')}"`;
}

export function BatchPanel() {
  const [file, setFile] = useState<File | null>(null);
  const [rows, setRows] = useState<BatchRowResult[]>([]);
  const [progress, setProgress] = useState<{ current: number; total: number } | null>(null);
  const [filter, setFilter] = useState<"ALL" | "VERIFIED_SAFE" | "NEEDS_REVIEW">("ALL");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const downloadSample = () => {
    const blob = new Blob([SAMPLE_CSV], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "sample_catalog.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const runBatch = async () => {
    if (!file) return;
    setLoading(true);
    setError("");
    setRows([]);
    setProgress(null);

    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await fetch(`${API_BASE}/api/batch/stream`, {
        method: "POST",
        body: formData,
      });

      if (!res.ok || !res.body) {
        const msg = await res.text();
        throw new Error(msg || `Batch upload failed (${res.status})`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() ?? "";

        for (const evt of events) {
          const line = evt.trim();
          if (!line.startsWith("data:")) continue;
          const payload = JSON.parse(line.slice(5).trim());
          if (payload.type === "start") {
            setProgress({ current: 0, total: payload.total });
          } else if (payload.type === "row") {
            setProgress({ current: payload.index, total: payload.total });
            setRows((prev) => [...prev, payload.result as BatchRowResult]);
          }
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Batch processing failed.");
    } finally {
      setLoading(false);
    }
  };

  const exportCsv = (onlyVerified: boolean) => {
    const subset = onlyVerified
      ? rows.filter((r) => r.metrics.verdict === "VERIFIED_SAFE")
      : rows;
    if (subset.length === 0) return;

    const header = [
      "row_index",
      "title",
      "brand",
      "part_number",
      "source_action",
      "verdict",
      "num_ground",
      "word_ground",
      "repair_applied",
      "description",
    ].join(",");

    const body = subset.map((r) =>
      [
        r.row_index,
        r.title,
        r.brand,
        r.part_number,
        r.source_action,
        r.metrics.verdict,
        r.metrics.num_ground,
        r.metrics.word_ground,
        r.metrics.repair_applied,
        r.description,
      ]
        .map(escapeCsv)
        .join(",")
    );

    const blob = new Blob([[header, ...body].join("\n")], {
      type: "text/csv;charset=utf-8;",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = onlyVerified ? "verified_safe_catalog.csv" : "full_audit_catalog.csv";
    a.click();
    URL.revokeObjectURL(url);
  };

  const filteredRows =
    filter === "ALL" ? rows : rows.filter((r) => r.metrics.verdict === filter);
  const verifiedCount = rows.filter((r) => r.metrics.verdict === "VERIFIED_SAFE").length;
  const repairedCount = rows.filter(
    (r) => r.metrics.repair_applied || r.source_action === "repaired_existing"
  ).length;

  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-base font-semibold text-slate-900 dark:text-white">
              <FileSpreadsheet className="h-5 w-5 text-indigo-500" />
              Bulk Supplier CSV Audit &amp; Safe Export
            </h2>
            <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
              Upload up to 25 SKUs (`title` and `features` required). Blank or non-compliant descriptions are generated &amp; auto-repaired automatically.
            </p>
          </div>
          <button
            type="button"
            onClick={downloadSample}
            className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            <Download className="h-3.5 w-3.5" /> Download Sample CSV
          </button>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-3">
          <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 py-3 text-xs font-medium text-slate-700 hover:border-indigo-400 hover:bg-indigo-50/40 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-200">
            <Upload className="h-4 w-4 text-indigo-500" />
            <span>{file ? file.name : "Choose UTF-8 CSV file..."}</span>
            <input
              type="file"
              accept=".csv,text/csv"
              className="hidden"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </label>

          <button
            type="button"
            disabled={!file || loading}
            onClick={runBatch}
            className="inline-flex cursor-pointer items-center gap-2 rounded-xl bg-indigo-600 px-4 py-3 text-xs font-semibold text-white shadow-xs hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" /> Processing Batch...
              </>
            ) : (
              "Run Batch Gatekeeper"
            )}
          </button>
        </div>

        {progress && (
          <div className="mt-4">
            <div className="flex justify-between text-xs text-slate-600 dark:text-slate-300">
              <span>Processed {progress.current} of {progress.total} SKUs</span>
              <span>{Math.round((progress.current / Math.max(progress.total, 1)) * 100)}%</span>
            </div>
            <div className="mt-1.5 h-2 w-full overflow-hidden rounded-full bg-slate-200 dark:bg-slate-800">
              <div
                className="h-full rounded-full bg-indigo-600 transition-all duration-300"
                style={{ width: `${(progress.current / Math.max(progress.total, 1)) * 100}%` }}
              />
            </div>
          </div>
        )}

        {error && (
          <div className="mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-300">
            {error}
          </div>
        )}
      </div>

      {rows.length > 0 && (
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2 text-xs">
              {(["ALL", "VERIFIED_SAFE", "NEEDS_REVIEW"] as const).map((tab) => (
                <button
                  key={tab}
                  type="button"
                  onClick={() => setFilter(tab)}
                  className={`cursor-pointer rounded-full px-3 py-1 font-medium ${
                    filter === tab
                      ? "bg-indigo-600 text-white"
                      : "bg-slate-100 text-slate-700 hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-300"
                  }`}
                >
                  {tab === "ALL"
                    ? `All (${rows.length})`
                    : tab === "VERIFIED_SAFE"
                    ? `Verified Safe (${verifiedCount})`
                    : `Needs Review (${rows.length - verifiedCount})`}
                </button>
              ))}
              <span className="rounded-full bg-indigo-50 px-2.5 py-1 font-medium text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                Auto-Repaired: {repairedCount}
              </span>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => exportCsv(true)}
                disabled={verifiedCount === 0}
                className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700 disabled:opacity-40"
              >
                <Download className="h-3.5 w-3.5" /> Export Verified CSV
              </button>
              <button
                type="button"
                onClick={() => exportCsv(false)}
                className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
              >
                <Download className="h-3.5 w-3.5" /> Full Audit CSV
              </button>
            </div>
          </div>

          <div className="mt-4 space-y-2.5">
            {filteredRows.map((row) => (
              <div
                key={row.row_index}
                className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 text-xs dark:border-slate-800 dark:bg-slate-950/60"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="font-semibold text-slate-900 dark:text-white">
                    #{row.row_index + 1} · {row.title}
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="rounded bg-slate-200 px-1.5 py-0.5 text-[10px] font-medium uppercase text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                      {row.source_action.replace("_", " ")}
                    </span>
                    <span
                      className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                        row.metrics.verdict === "VERIFIED_SAFE"
                          ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300"
                          : "bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300"
                      }`}
                    >
                      {row.metrics.verdict === "VERIFIED_SAFE" ? (
                        <CheckCircle2 className="h-3 w-3" />
                      ) : (
                        <ShieldAlert className="h-3 w-3" />
                      )}
                      {row.metrics.verdict}
                    </span>
                  </div>
                </div>
                <p className="mt-1.5 text-slate-700 dark:text-slate-300">{row.description}</p>
                <div className="mt-2 flex flex-wrap gap-3 text-[11px] text-slate-500 dark:text-slate-400">
                  <span>Num Ground: {Math.round(row.metrics.num_ground * 100)}%</span>
                  <span>Word Ground: {Math.round(row.metrics.word_ground * 100)}%</span>
                  <span>Coverage: {Math.round(row.metrics.coverage_ratio * 100)}%</span>
                  {row.metrics.repair_applied && (
                    <span className="text-indigo-600 dark:text-indigo-400">
                      Auto-repaired: {row.metrics.repaired_issues.join(", ")}
                    </span>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
