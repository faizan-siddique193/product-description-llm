import { useMemo, useState } from "react";
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Code2,
  Copy,
  Download,
  Eye,
  GitCompare,
  Pencil,
  RotateCcw,
  ScanSearch,
  ShieldAlert,
  ShieldCheck,
  ShoppingBag,
  Wrench,
} from "lucide-react";
import type { GenerateRequest, GroundingMetrics } from "../types";
import {
  analyzeGeneratedTokens,
  computeWordDiff,
  type HighlightToken,
} from "../utils/groundingHighlight";
import { MetricBar } from "./MetricBar";

type ViewMode = "clean" | "xray" | "diff" | "listing";

interface OutputPanelProps {
  form: GenerateRequest;
  generated: string;
  editedText: string | null;
  diffBaseline: string;
  diffBaselineLabel: string;
  loading: boolean;
  metrics: GroundingMetrics | null;
  promptUsed: string;
  onEditText: (text: string | null) => void;
}

const ATTR_LABELS: Record<string, string> = {
  brand: "Brand",
  part_number: "Part #",
  model_number: "Model #",
  material: "Material",
  color: "Color",
  specs: "Specs",
};

export function OutputPanel({
  form,
  generated,
  editedText,
  diffBaseline,
  diffBaselineLabel,
  loading,
  metrics,
  promptUsed,
  onEditText,
}: OutputPanelProps) {
  const [viewMode, setViewMode] = useState<ViewMode>("clean");
  const [isEditing, setIsEditing] = useState(false);
  const [copied, setCopied] = useState(false);
  const [drawerTab, setDrawerTab] = useState<"none" | "prompt" | "curl">("none");
  const [activeToken, setActiveToken] = useState<HighlightToken | null>(null);

  const activeText = editedText ?? generated;
  const isModified = editedText !== null && editedText !== generated;

  const tokens = useMemo(
    () => (activeText ? analyzeGeneratedTokens(activeText, form) : []),
    [activeText, form]
  );

  const diffChunks = useMemo(
    () => (activeText && diffBaseline.trim() ? computeWordDiff(diffBaseline, activeText) : []),
    [diffBaseline, activeText]
  );

  const liveWordCount = useMemo(
    () => (activeText.trim() ? activeText.trim().split(/\s+/).length : 0),
    [activeText]
  );

  const handleCopy = async () => {
    if (!activeText) return;
    await navigator.clipboard.writeText(activeText);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  const handleDownloadJson = () => {
    if (!activeText) return;
    const blob = new Blob(
      [
        JSON.stringify(
          { input: form, description: activeText, human_edited: isModified, metrics },
          null,
          2
        ),
      ],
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

  const coverageEntries = metrics ? Object.entries(metrics.attribute_coverage) : [];

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1 rounded-lg bg-slate-100 p-1 text-xs dark:bg-slate-800">
          {[
            { id: "clean" as const, label: "Clean Copy", icon: Eye },
            { id: "xray" as const, label: "Grounding X-Ray", icon: ScanSearch },
            { id: "diff" as const, label: "Smart Diff", icon: GitCompare },
            { id: "listing" as const, label: "Listing Preview", icon: ShoppingBag },
          ].map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              onClick={() => setViewMode(id)}
              className={`inline-flex cursor-pointer items-center gap-1.5 rounded-md px-2 py-1 font-medium transition ${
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
          {activeText && (
            <span className="rounded-md bg-slate-100 px-2 py-1 text-[11px] font-medium text-slate-600 dark:bg-slate-800 dark:text-slate-300">
              {metrics && !isModified
                ? `${metrics.n_words}w · ${metrics.latency_ms} ms`
                : `${liveWordCount}w`}
            </span>
          )}
          <button
            type="button"
            onClick={handleCopy}
            disabled={!activeText}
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
            disabled={!activeText}
            title="Export JSON"
            className="inline-flex cursor-pointer items-center rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-50 disabled:opacity-40 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
          >
            <Download className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* Main Output Canvas */}
      <div className="mt-3 min-h-40 overflow-hidden break-words rounded-xl border border-slate-200 bg-slate-50/70 p-4 text-sm leading-relaxed dark:border-slate-800 dark:bg-slate-950/60">
        {!activeText ? (
          <div className="flex h-32 items-center justify-center text-center text-xs text-slate-400">
            Select a sample SKU on the left or enter specs and click{" "}
            <strong className="mx-1 text-slate-600 dark:text-slate-300">Generate Description</strong>.
          </div>
        ) : viewMode === "clean" ? (
          <div>
            <div className="mb-2 flex items-center justify-between text-[11px]">
              <span className="text-slate-400">
                {isModified ? "Human-edited draft" : "Spec-locked copy"}
              </span>
              {!loading && (
                <div className="flex items-center gap-2">
                  {isModified && (
                    <button
                      type="button"
                      onClick={() => {
                        onEditText(null);
                        setIsEditing(false);
                      }}
                      className="inline-flex cursor-pointer items-center gap-1 font-medium text-amber-600 hover:underline dark:text-amber-400"
                    >
                      <RotateCcw className="h-3 w-3" /> Revert to AI
                    </button>
                  )}
                  <button
                    type="button"
                    onClick={() => setIsEditing((e) => !e)}
                    className="inline-flex cursor-pointer items-center gap-1 font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                  >
                    <Pencil className="h-3 w-3" /> {isEditing ? "Done editing" : "Edit inline"}
                  </button>
                </div>
              )}
            </div>

            {isEditing ? (
              <textarea
                rows={5}
                value={activeText}
                onChange={(e) => onEditText(e.target.value)}
                className="w-full rounded-lg border border-indigo-300 bg-white p-3 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none dark:border-indigo-700 dark:bg-slate-900 dark:text-slate-100"
              />
            ) : (
              <p className="text-slate-800 dark:text-slate-100">
                {activeText}
                {loading && (
                  <span className="ml-1 inline-block h-4 w-1.5 animate-pulse bg-indigo-500 align-middle" />
                )}
              </p>
            )}
          </div>
        ) : viewMode === "xray" ? (
          <div>
            <p className="leading-7 text-slate-800 dark:text-slate-100">
              {tokens.map((tok, i) => {
                if (tok.status === "grounded-number") {
                  return (
                    <span
                      key={i}
                      onMouseEnter={() => setActiveToken(tok)}
                      onClick={() => setActiveToken(tok)}
                      className="cursor-help rounded bg-emerald-100 px-1 py-0.5 font-semibold text-emerald-800 ring-emerald-400 hover:ring-1 dark:bg-emerald-950 dark:text-emerald-300"
                    >
                      {tok.text}
                    </span>
                  );
                }
                if (tok.status === "grounded-word") {
                  return (
                    <span
                      key={i}
                      onMouseEnter={() => setActiveToken(tok)}
                      onClick={() => setActiveToken(tok)}
                      className="cursor-help rounded bg-indigo-50 px-0.5 text-indigo-900 hover:bg-indigo-100 dark:bg-indigo-950/60 dark:text-indigo-200"
                    >
                      {tok.text}
                    </span>
                  );
                }
                if (tok.status === "novel-number") {
                  return (
                    <span
                      key={i}
                      onMouseEnter={() => setActiveToken(tok)}
                      onClick={() => setActiveToken(tok)}
                      className="cursor-help rounded bg-rose-100 px-1 py-0.5 font-semibold text-rose-800 underline decoration-wavy dark:bg-rose-950 dark:text-rose-300"
                    >
                      {tok.text}
                    </span>
                  );
                }
                if (tok.status === "novel-word") {
                  return (
                    <span
                      key={i}
                      onMouseEnter={() => setActiveToken(tok)}
                      onClick={() => setActiveToken(tok)}
                      className="cursor-help rounded bg-amber-50 px-0.5 text-amber-900 hover:bg-amber-100 dark:bg-amber-950/40 dark:text-amber-200"
                    >
                      {tok.text}
                    </span>
                  );
                }
                return <span key={i}>{tok.text}</span>;
              })}
            </p>

            <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 pt-2.5 text-[11px] dark:border-slate-800">
              <div className="flex flex-wrap gap-3 text-slate-500 dark:text-slate-400">
                <span className="inline-flex items-center gap-1">
                  <span className="h-2.5 w-2.5 rounded bg-emerald-400" /> Number
                </span>
                <span className="inline-flex items-center gap-1">
                  <span className="h-2.5 w-2.5 rounded bg-indigo-300" /> Term
                </span>
                <span className="inline-flex items-center gap-1">
                  <span className="h-2.5 w-2.5 rounded bg-amber-300" /> Novel
                </span>
                <span className="inline-flex items-center gap-1">
                  <span className="h-2.5 w-2.5 rounded bg-rose-400" /> Ungrounded #
                </span>
              </div>
              <span className="rounded bg-white px-2 py-0.5 font-medium text-slate-700 shadow-2xs dark:bg-slate-900 dark:text-slate-200">
                {activeToken
                  ? `"${activeToken.text.trim()}" → ${activeToken.source}`
                  : "Hover any highlighted term"}
              </span>
            </div>
          </div>
        ) : viewMode === "diff" ? (
          <div>
            {!diffBaseline.trim() ? (
              <p className="py-6 text-center text-xs text-slate-400">
                Click <strong>Diff</strong> on a past session run on the left, or paste{" "}
                <strong>Baseline Copy</strong> in the form to view word-level diffs.
              </p>
            ) : (
              <div>
                <div className="mb-2 flex items-center justify-between text-[11px] text-slate-500 dark:text-slate-400">
                  <span>Comparing against: {diffBaselineLabel}</span>
                  <span>
                    <span className="rounded bg-rose-100 px-1 text-rose-700 line-through dark:bg-rose-950 dark:text-rose-300">
                      removed
                    </span>{" "}
                    <span className="rounded bg-emerald-100 px-1 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300">
                      added
                    </span>
                  </span>
                </div>
                <div className="flex flex-wrap items-baseline gap-x-1 gap-y-1.5 text-slate-800 dark:text-slate-100">
                  {diffChunks.map((c, idx) => {
                    if (c.kind === "added") {
                      return (
                        <span
                          key={idx}
                          className="break-words rounded bg-emerald-100 px-1 py-0.5 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300"
                        >
                          {c.text}
                        </span>
                      );
                    }
                    if (c.kind === "removed") {
                      return (
                        <span
                          key={idx}
                          className="break-words rounded bg-rose-100 px-1 py-0.5 text-rose-700 line-through dark:bg-rose-950 dark:text-rose-300"
                        >
                          {c.text}
                        </span>
                      );
                    }
                    return (
                      <span key={idx} className="break-words">
                        {c.text}
                      </span>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        ) : (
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
              {activeText}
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

      {/* Gatekeeper Audit Panel */}
      {metrics && (
        <div className="mt-4 space-y-3">
          {/* Auto-repair notice */}
          {metrics.repair_applied && (
            <div className="rounded-xl border border-indigo-200 bg-indigo-50 px-3 py-2 text-xs text-indigo-900 dark:border-indigo-900 dark:bg-indigo-950/50 dark:text-indigo-200">
              <div className="flex items-center gap-1.5 font-semibold">
                <Wrench className="h-3.5 w-3.5 text-indigo-600 dark:text-indigo-400" />
                Auto-Repaired Before Delivery
              </div>
              {metrics.repaired_issues.length > 0 && (
                <p className="mt-1 text-[11px] text-indigo-700 dark:text-indigo-300">
                  Resolved: {metrics.repaired_issues.join(" · ")}
                </p>
              )}
            </div>
          )}

          {/* Overall Verdict */}
          <div
            className={`flex items-center justify-between gap-2 rounded-xl border px-3 py-2 text-xs font-medium ${
              metrics.verdict === "VERIFIED_SAFE"
                ? "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/50 dark:text-emerald-300"
                : "border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-900 dark:bg-amber-950/50 dark:text-amber-300"
            }`}
          >
            <span className="inline-flex items-center gap-1.5">
              {metrics.verdict === "VERIFIED_SAFE" ? (
                <>
                  <ShieldCheck className="h-4 w-4 shrink-0 text-emerald-600" />
                  Gatekeeper Verdict: VERIFIED SAFE
                </>
              ) : (
                <>
                  <ShieldAlert className="h-4 w-4 shrink-0 text-amber-600" />
                  Gatekeeper Verdict: NEEDS REVIEW
                </>
              )}
            </span>
            <span className="text-[11px] opacity-80">
              {metrics.compliance_passed ? "Policy OK" : "Policy Blocker"}
            </span>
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

          {/* Rufus / Attribute Coverage Checklist */}
          {coverageEntries.length > 0 && (
            <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 dark:border-slate-800 dark:bg-slate-800/40">
              <div className="flex items-center justify-between text-xs font-semibold text-slate-700 dark:text-slate-200">
                <span>Rufus / Attribute Fact Coverage</span>
                <span>{Math.round(metrics.coverage_ratio * 100)}%</span>
              </div>
              <div className="mt-2 flex flex-wrap gap-1.5">
                {coverageEntries.map(([key, ok]) => (
                  <span
                    key={key}
                    className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium ${
                      ok
                        ? "bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300"
                        : "bg-slate-200 text-slate-600 dark:bg-slate-800 dark:text-slate-400"
                    }`}
                  >
                    {ok ? (
                      <CheckCircle2 className="h-3 w-3" />
                    ) : (
                      <AlertTriangle className="h-3 w-3" />
                    )}
                    {ATTR_LABELS[key] ?? key}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Policy / Material / Claim Linter Findings */}
          {(metrics.violations.length > 0 ||
            metrics.material_issues.length > 0 ||
            metrics.claim_issues.length > 0) && (
            <div className="space-y-1.5 rounded-xl border border-rose-200 bg-rose-50/70 p-3 text-xs dark:border-rose-900 dark:bg-rose-950/30">
              <div className="font-semibold text-rose-800 dark:text-rose-300">
                Compliance &amp; Spec Alerts
              </div>
              {metrics.violations.map((v, idx) => (
                <div key={idx} className="text-[11px] text-rose-700 dark:text-rose-200">
                  <span className="mr-1 rounded bg-rose-200 px-1 py-0.5 font-semibold uppercase text-rose-900 dark:bg-rose-900 dark:text-rose-100">
                    {v.severity}
                  </span>
                  <strong>&ldquo;{v.phrase}&rdquo;</strong> ({v.category}) — {v.reason}
                </div>
              ))}
              {metrics.material_issues.map((m, idx) => (
                <div key={`m-${idx}`} className="text-[11px] text-rose-700 dark:text-rose-200">
                  • {m}
                </div>
              ))}
              {metrics.claim_issues.map((c, idx) => (
                <div key={`c-${idx}`} className="text-[11px] text-rose-700 dark:text-rose-200">
                  • {c}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Developer Drawer */}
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
