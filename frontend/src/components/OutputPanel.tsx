import { useMemo, useState } from "react";
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Code2,
  Copy,
  Download,
  Eye,
  ScanSearch,
  ShoppingBag,
} from "lucide-react";
import type { GenerateRequest, GroundingMetrics } from "../types";
import { analyzeGeneratedTokens } from "../utils/groundingHighlight";
import { MetricBar } from "./MetricBar";

type ViewMode = "clean" | "xray" | "listing";

interface OutputPanelProps {
  form: GenerateRequest;
  generated: string;
  loading: boolean;
  metrics: GroundingMetrics | null;
  promptUsed: string;
}

export function OutputPanel({
  form,
  generated,
  loading,
  metrics,
  promptUsed,
}: OutputPanelProps) {
  const [viewMode, setViewMode] = useState<ViewMode>("clean");
  const [copied, setCopied] = useState(false);
  const [drawerTab, setDrawerTab] = useState<"none" | "prompt" | "curl">("none");

  const tokens = useMemo(
    () => (generated ? analyzeGeneratedTokens(generated, form) : []),
    [generated, form]
  );

  const liveWordCount = useMemo(
    () => (generated.trim() ? generated.trim().split(/\s+/).length : 0),
    [generated]
  );

  const handleCopy = async () => {
    if (!generated) return;
    await navigator.clipboard.writeText(generated);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const handleDownloadJson = () => {
    if (!generated) return;
    const blob = new Blob(
      [JSON.stringify({ input: form, description: generated, metrics }, null, 2)],
      { type: "application/json" }
    );
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "product-description-result.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  const curlSnippet = `curl -X POST http://127.0.0.1:8000/api/generate \\\n  -H "Content-Type: application/json" \\\n  -d '${JSON.stringify({
    title: form.title,
    brand: form.brand,
    features: form.features.filter((f) => f.trim()),
    temperature: form.temperature,
  })}'`;

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1 rounded-lg bg-slate-100 p-1 text-xs dark:bg-slate-800">
          {[
            { id: "clean" as const, label: "Clean Copy", icon: Eye },
            { id: "xray" as const, label: "Grounding X-Ray", icon: ScanSearch },
            { id: "listing" as const, label: "Listing Preview", icon: ShoppingBag },
          ].map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => setViewMode(id)}
              className={`inline-flex cursor-pointer items-center gap-1.5 rounded-md px-2.5 py-1 font-medium transition ${
                viewMode === id
                  ? "bg-white text-indigo-600 shadow-xs dark:bg-slate-900 dark:text-indigo-400"
                  : "text-slate-600 hover:text-slate-900 dark:text-slate-300"
              }`}
            >
              <Icon className="h-3.5 w-3.5" /> {label}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-1.5">
          {generated && (
            <span className="rounded-md bg-slate-100 px-2 py-1 text-[11px] font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
              {metrics ? `${metrics.n_words} words · ${metrics.latency_ms} ms` : `${liveWordCount} words`}
            </span>
          )}
          <button
            type="button"
            onClick={handleCopy}
            disabled={!generated}
            className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800"
          >
            {copied ? (
              <>
                <Check className="h-3.5 w-3.5 text-emerald-600" /> Copied
              </>
            ) : (
              <>
                <Copy className="h-3.5 w-3.5" /> Copy
              </>
            )}
          </button>
          <button
            type="button"
            onClick={handleDownloadJson}
            disabled={!generated}
            title="Export JSON"
            className="inline-flex cursor-pointer items-center rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-50 disabled:opacity-40 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
          >
            <Download className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Main Content View */}
      <div className="mt-3 min-h-40 rounded-xl border border-slate-200 bg-slate-50/70 p-4 text-sm leading-relaxed dark:border-slate-800 dark:bg-slate-950/60">
        {!generated ? (
          <div className="flex h-32 items-center justify-center text-center text-xs text-slate-400">
            Select a test preset above or enter product specs and press{" "}
            <strong className="mx-1 text-slate-600 dark:text-slate-300">Generate Description</strong>.
          </div>
        ) : viewMode === "clean" ? (
          <p className="text-slate-800 dark:text-slate-100">
            {generated}
            {loading && (
              <span className="ml-1 inline-block h-4 w-1.5 animate-pulse bg-indigo-500 align-middle" />
            )}
          </p>
        ) : viewMode === "xray" ? (
          <div>
            <p className="leading-7 text-slate-800 dark:text-slate-100">
              {tokens.map((tok, i) => {
                if (tok.status === "grounded-number") {
                  return (
                    <span
                      key={i}
                      title="Grounded number / part code"
                      className="rounded bg-emerald-100 px-1 py-0.5 font-semibold text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300"
                    >
                      {tok.text}
                    </span>
                  );
                }
                if (tok.status === "grounded-word") {
                  return (
                    <span
                      key={i}
                      title="Grounded in input attributes"
                      className="rounded bg-indigo-50 px-0.5 text-indigo-900 dark:bg-indigo-950/60 dark:text-indigo-200"
                    >
                      {tok.text}
                    </span>
                  );
                }
                if (tok.status === "novel-number") {
                  return (
                    <span
                      key={i}
                      title="Warning: number not found in inputs"
                      className="rounded bg-rose-100 px-1 py-0.5 font-semibold text-rose-800 underline decoration-wavy dark:bg-rose-950 dark:text-rose-300"
                    >
                      {tok.text}
                    </span>
                  );
                }
                if (tok.status === "novel-word") {
                  return (
                    <span
                      key={i}
                      title="Connecting / novel word"
                      className="rounded bg-amber-50 px-0.5 text-amber-900 dark:bg-amber-950/40 dark:text-amber-200"
                    >
                      {tok.text}
                    </span>
                  );
                }
                return <span key={i}>{tok.text}</span>;
              })}
            </p>
            <div className="mt-3 flex flex-wrap gap-3 border-t border-slate-200 pt-2.5 text-[11px] text-slate-500 dark:border-slate-800">
              <span className="inline-flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded bg-emerald-400" /> Grounded Number/Code
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded bg-indigo-300" /> Grounded Term
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded bg-amber-300" /> Novel Phrasing
              </span>
              <span className="inline-flex items-center gap-1">
                <span className="h-2.5 w-2.5 rounded bg-rose-400" /> Ungrounded Number
              </span>
            </div>
          </div>
        ) : (
          /* E-Commerce Listing Preview */
          <div className="space-y-3 rounded-lg border border-slate-200 bg-white p-4 dark:border-slate-800 dark:bg-slate-900">
            <div className="flex flex-wrap items-center gap-2 text-[11px]">
              {form.brand && (
                <span className="rounded bg-indigo-50 px-2 py-0.5 font-semibold text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                  {form.brand}
                </span>
              )}
              {form.product_type && (
                <span className="text-slate-500 dark:text-slate-400">{form.product_type}</span>
              )}
              {form.part_number && (
                <span className="ml-auto font-mono text-slate-500">Part #{form.part_number}</span>
              )}
            </div>
            <h3 className="text-base font-semibold text-slate-900 dark:text-white">
              {form.title}
            </h3>
            <p className="text-sm leading-relaxed text-slate-700 dark:text-slate-200">
              {generated}
            </p>
            <div className="border-t border-slate-100 pt-2 dark:border-slate-800">
              <p className="text-xs font-semibold text-slate-700 dark:text-slate-300">
                About this item
              </p>
              <ul className="mt-1 list-disc space-y-1 pl-4 text-xs text-slate-600 dark:text-slate-400">
                {form.features
                  .filter((f) => f.trim())
                  .map((f, idx) => (
                    <li key={idx}>{f}</li>
                  ))}
              </ul>
            </div>
          </div>
        )}
      </div>

      {/* Live Guardrail Metrics */}
      {metrics && (
        <div className="mt-4 space-y-3">
          <div
            className={`flex items-center gap-2 rounded-xl border px-3 py-2 text-xs font-medium ${
              metrics.grounding_passed
                ? "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/50 dark:text-emerald-300"
                : "border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-900 dark:bg-amber-950/50 dark:text-amber-300"
            }`}
          >
            {metrics.grounding_passed ? (
              <>
                <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
                Grounding Guardrail Passed — numbers &amp; product claims verified against inputs
              </>
            ) : (
              <>
                <AlertTriangle className="h-4 w-4 shrink-0 text-amber-600" />
                Grounding Warning — output contains numbers or terms absent from inputs
              </>
            )}
          </div>

          <div className="grid grid-cols-3 gap-2.5">
            <MetricBar
              label="Number Grounding"
              value={metrics.num_ground}
              hint="Target >= 85%"
              tone="emerald"
            />
            <MetricBar
              label="Word Grounding"
              value={metrics.word_ground}
              hint="Target >= 36%"
              tone="indigo"
            />
            <MetricBar
              label="4-gram Copy"
              value={metrics.copy_ratio}
              hint="Target <= 65%"
              tone="amber"
            />
          </div>
        </div>
      )}

      {/* Developer Drawer: Prompt & API cURL */}
      <div className="mt-4 flex flex-wrap items-center gap-3 border-t border-slate-100 pt-3 text-xs dark:border-slate-800">
        {promptUsed && (
          <button
            type="button"
            onClick={() => setDrawerTab((t) => (t === "prompt" ? "none" : "prompt"))}
            className="cursor-pointer font-medium text-indigo-600 hover:underline dark:text-indigo-400"
          >
            {drawerTab === "prompt" ? "Hide model prompt" : "Inspect model prompt"}
          </button>
        )}
        <button
          type="button"
          onClick={() => setDrawerTab((t) => (t === "curl" ? "none" : "curl"))}
          className="inline-flex cursor-pointer items-center gap-1 font-medium text-slate-600 hover:underline dark:text-slate-300"
        >
          <Code2 className="h-3.5 w-3.5" />
          {drawerTab === "curl" ? "Hide API cURL" : "API cURL"}
        </button>
      </div>

      {drawerTab === "prompt" && promptUsed && (
        <pre className="mt-2 max-h-48 overflow-auto rounded-lg bg-slate-900 p-3 text-[11px] text-slate-100">
          {promptUsed}
        </pre>
      )}
      {drawerTab === "curl" && (
        <pre className="mt-2 max-h-48 overflow-auto rounded-lg bg-slate-900 p-3 text-[11px] text-emerald-300">
          {curlSnippet}
        </pre>
      )}
    </div>
  );
}
