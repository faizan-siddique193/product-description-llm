import { useState } from "react";
import {
  ArrowDown,
  ArrowUp,
  ChevronDown,
  ChevronUp,
  FileText,
  Loader2,
  Plus,
  RotateCcw,
  SlidersHorizontal,
  Sparkles,
  Square,
  Trash2,
} from "lucide-react";
import type { GenerateRequest } from "../types";

interface ProductFormProps {
  form: GenerateRequest;
  draftText: string;
  loading: boolean;
  error: string;
  submitLabel?: string;
  onChange: <K extends keyof GenerateRequest>(key: K, value: GenerateRequest[K]) => void;
  onDraftChange: (value: string) => void;
  onReset: () => void;
  onSubmit: (e: React.FormEvent) => void;
  onStop: () => void;
}

const OPTIONAL_FIELDS: Array<{ key: keyof GenerateRequest; label: string; placeholder: string }> = [
  { key: "brand", label: "Brand", placeholder: "e.g. GE" },
  { key: "product_type", label: "Category", placeholder: "e.g. Heating Elements" },
  { key: "part_number", label: "Part Number", placeholder: "e.g. WE11M23" },
  { key: "model_number", label: "Model Number", placeholder: "e.g. KRD306F" },
  { key: "material", label: "Material", placeholder: "e.g. Stainless Steel" },
  { key: "color", label: "Color / Finish", placeholder: "e.g. White" },
];

export function ProductForm({
  form,
  draftText,
  loading,
  error,
  submitLabel = "Generate Description",
  onChange,
  onDraftChange,
  onReset,
  onSubmit,
  onStop,
}: ProductFormProps) {
  const [showAttrs, setShowAttrs] = useState(true);
  const [showDraft, setShowDraft] = useState(false);

  const filledAttributes =
    OPTIONAL_FIELDS.filter((f) => String(form[f.key]).trim().length > 0).length +
    (form.specs_text.trim() ? 1 : 0);
  const nonEmptyFeatures = form.features.filter((f) => f.trim().length > 0).length;

  const updateFeature = (idx: number, value: string) => {
    const next = [...form.features];
    next[idx] = value;
    onChange("features", next);
  };

  const handleFeaturePaste = (idx: number, e: React.ClipboardEvent<HTMLInputElement>) => {
    const pasted = e.clipboardData.getData("text");
    if (!pasted.includes("\n")) return;
    e.preventDefault();
    const lines = pasted
      .split(/\r?\n/)
      .map((l) => l.replace(/^[-•*]\s*/, "").trim())
      .filter(Boolean);
    if (lines.length === 0) return;
    const next = [...form.features];
    next.splice(idx, 1, ...lines);
    onChange("features", next.slice(0, 10));
  };

  const moveFeature = (idx: number, dir: -1 | 1) => {
    const target = idx + dir;
    if (target < 0 || target >= form.features.length) return;
    const next = [...form.features];
    [next[idx], next[target]] = [next[target], next[idx]];
    onChange("features", next);
  };

  const addFeature = () => {
    if (form.features.length >= 10) return;
    onChange("features", [...form.features, ""]);
  };

  const removeFeature = (idx: number) => {
    if (form.features.length <= 1) return;
    onChange(
      "features",
      form.features.filter((_, i) => i !== idx)
    );
  };

  return (
    <form
      onSubmit={onSubmit}
      className="flex flex-col rounded-2xl border border-slate-200 bg-white shadow-xs dark:border-slate-800 dark:bg-slate-900"
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 px-5 py-3.5 dark:border-slate-800">
        <div>
          <h2 className="text-sm font-semibold text-slate-800 dark:text-slate-100">
            Source-of-Truth Catalog Inputs
          </h2>
          <p className="text-[11px] text-slate-500 dark:text-slate-400">
            {filledAttributes}/7 specs filled · {nonEmptyFeatures} verified feature bullets
          </p>
        </div>
        <button
          type="button"
          onClick={onReset}
          className="inline-flex cursor-pointer items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-600 transition hover:bg-slate-50 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
        >
          <RotateCcw className="h-3.5 w-3.5" /> Clear
        </button>
      </div>

      <div className="space-y-4 p-5">
        <div>
          <label className="block text-xs font-semibold text-slate-700 dark:text-slate-200">
            Product Title *
          </label>
          <input
            type="text"
            required
            value={form.title}
            onChange={(e) => onChange("title", e.target.value)}
            placeholder="e.g. GE WE11M23 Heating Element Assembly for Electric Dryers"
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
          />
        </div>

        {/* Key Features */}
        <div>
          <div className="flex items-center justify-between">
            <label className="block text-xs font-semibold text-slate-700 dark:text-slate-200">
              Key Feature Bullets *{" "}
              <span className="font-normal text-slate-400">(paste multi-line to split)</span>
            </label>
            <button
              type="button"
              onClick={addFeature}
              disabled={form.features.length >= 10}
              className="inline-flex cursor-pointer items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-700 disabled:opacity-40 dark:text-indigo-400"
            >
              <Plus className="h-3.5 w-3.5" /> Add bullet
            </button>
          </div>
          <div className="mt-1.5 space-y-2">
            {form.features.map((feat, idx) => (
              <div key={idx} className="flex items-center gap-1.5">
                <span className="w-4 text-center text-[11px] font-medium text-slate-400">
                  {idx + 1}.
                </span>
                <input
                  type="text"
                  value={feat}
                  onChange={(e) => updateFeature(idx, e.target.value)}
                  onPaste={(e) => handleFeaturePaste(idx, e)}
                  placeholder={`Feature bullet ${idx + 1}`}
                  className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
                />
                <button
                  type="button"
                  onClick={() => moveFeature(idx, -1)}
                  disabled={idx === 0}
                  className="cursor-pointer rounded p-1 text-slate-400 hover:bg-slate-100 disabled:opacity-25 dark:hover:bg-slate-800"
                  title="Move up"
                >
                  <ArrowUp className="h-3.5 w-3.5" />
                </button>
                <button
                  type="button"
                  onClick={() => moveFeature(idx, 1)}
                  disabled={idx === form.features.length - 1}
                  className="cursor-pointer rounded p-1 text-slate-400 hover:bg-slate-100 disabled:opacity-25 dark:hover:bg-slate-800"
                  title="Move down"
                >
                  <ArrowDown className="h-3.5 w-3.5" />
                </button>
                {form.features.length > 1 && (
                  <button
                    type="button"
                    onClick={() => removeFeature(idx)}
                    className="cursor-pointer rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950/50"
                    title="Remove"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>

        {/* Collapsible Structured Attributes */}
        <div className="rounded-xl border border-slate-200 dark:border-slate-800">
          <button
            type="button"
            onClick={() => setShowAttrs((s) => !s)}
            className="flex w-full cursor-pointer items-center justify-between px-3.5 py-2.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:text-slate-200 dark:hover:bg-slate-800/50"
          >
            <span>Structured Attributes &amp; Specs ({filledAttributes}/7)</span>
            {showAttrs ? (
              <ChevronUp className="h-4 w-4 text-slate-400" />
            ) : (
              <ChevronDown className="h-4 w-4 text-slate-400" />
            )}
          </button>

          {showAttrs && (
            <div className="space-y-3 border-t border-slate-100 p-3.5 dark:border-slate-800">
              <div className="grid grid-cols-2 gap-3">
                {OPTIONAL_FIELDS.map((field) => (
                  <div key={field.key}>
                    <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400">
                      {field.label}
                    </label>
                    <input
                      type="text"
                      value={String(form[field.key])}
                      onChange={(e) => onChange(field.key, e.target.value)}
                      placeholder={field.placeholder}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
                    />
                  </div>
                ))}
              </div>
              <div>
                <label className="block text-[11px] font-medium text-slate-600 dark:text-slate-400">
                  Technical Specifications
                </label>
                <input
                  type="text"
                  value={form.specs_text}
                  onChange={(e) => onChange("specs_text", e.target.value)}
                  placeholder="dimensions: 1.5 x 2.5 x 3.5 inches; weight: 1 pounds"
                  className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
                />
              </div>
            </div>
          )}
        </div>

        {/* Optional Existing Draft for Smart Diff */}
        <div className="rounded-xl border border-slate-200 dark:border-slate-800">
          <button
            type="button"
            onClick={() => setShowDraft((s) => !s)}
            className="flex w-full cursor-pointer items-center justify-between px-3.5 py-2.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:text-slate-200 dark:hover:bg-slate-800/50"
          >
            <span className="inline-flex items-center gap-1.5">
              <FileText className="h-3.5 w-3.5 text-slate-400" />
              Baseline / Existing Copy (for Smart Diff)
            </span>
            {showDraft ? (
              <ChevronUp className="h-4 w-4 text-slate-400" />
            ) : (
              <ChevronDown className="h-4 w-4 text-slate-400" />
            )}
          </button>
          {showDraft && (
            <div className="border-t border-slate-100 p-3 dark:border-slate-800">
              <textarea
                rows={3}
                value={draftText}
                onChange={(e) => onDraftChange(e.target.value)}
                placeholder="Paste an existing catalog description or competitor blurb to compare word-level diffs against the AI output..."
                className="w-full rounded-lg border border-slate-300 bg-white p-2.5 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
              />
            </div>
          )}
        </div>

        {/* Decoding Controls */}
        <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-3 dark:border-slate-800 dark:bg-slate-800/40">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-slate-700 dark:text-slate-200">
              <SlidersHorizontal className="h-3.5 w-3.5 text-indigo-500" /> Decoding Controls
            </span>
            <div className="flex items-center gap-1 text-xs">
              {[
                { label: "Greedy (0.0)", val: 0.0 },
                { label: "Balanced (0.3)", val: 0.3 },
                { label: "Creative (0.6)", val: 0.6 },
              ].map((mode) => (
                <button
                  key={mode.label}
                  type="button"
                  onClick={() => onChange("temperature", mode.val)}
                  className={`cursor-pointer rounded-md px-2 py-0.5 text-[11px] font-medium transition ${
                    Math.abs(form.temperature - mode.val) < 0.01
                      ? "bg-indigo-600 text-white"
                      : "bg-white text-slate-600 hover:bg-slate-100 dark:bg-slate-900 dark:text-slate-300"
                  }`}
                >
                  {mode.label}
                </button>
              ))}
            </div>
          </div>

          <div className="mt-3 grid grid-cols-2 gap-4 text-xs">
            <div>
              <div className="flex justify-between text-slate-600 dark:text-slate-300">
                <span>Temperature</span>
                <span className="font-semibold">{form.temperature.toFixed(1)}</span>
              </div>
              <input
                type="range"
                min={0}
                max={1}
                step={0.1}
                value={form.temperature}
                onChange={(e) => onChange("temperature", parseFloat(e.target.value))}
                className="mt-1 w-full accent-indigo-600"
              />
            </div>
            <div>
              <div className="flex justify-between text-slate-600 dark:text-slate-300">
                <span>Max Tokens</span>
                <span className="font-semibold">{form.max_tokens}</span>
              </div>
              <input
                type="range"
                min={60}
                max={320}
                step={20}
                value={form.max_tokens}
                onChange={(e) => onChange("max_tokens", parseInt(e.target.value, 10))}
                className="mt-1 w-full accent-indigo-600"
              />
            </div>
          </div>
        </div>

        {error && (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-300">
            {error}
          </div>
        )}
      </div>

      {/* Sticky Footer Action Bar */}
      <div className="sticky bottom-0 flex items-center justify-between gap-3 rounded-b-2xl border-t border-slate-100 bg-white/95 px-5 py-3 backdrop-blur dark:border-slate-800 dark:bg-slate-900/95">
        <span className="text-[11px] text-slate-400">Shortcut: Ctrl + Enter</span>
        <div className="flex items-center gap-2">
          {loading && (
            <button
              type="button"
              onClick={onStop}
              className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-rose-300 bg-rose-50 px-3 py-2 text-xs font-semibold text-rose-700 hover:bg-rose-100 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-300"
            >
              <Square className="h-3.5 w-3.5 fill-current" /> Stop
            </button>
          )}
          <button
            type="submit"
            disabled={loading}
            className="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-xs transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {loading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" /> Streaming...
              </>
            ) : (
              <>
                <Sparkles className="h-4 w-4" /> {submitLabel}
              </>
            )}
          </button>
        </div>
      </div>
    </form>
  );
}
