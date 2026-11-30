import { useEffect, useState } from "react";
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  Copy,
  Loader2,
  Plus,
  Sparkles,
  Trash2,
} from "lucide-react";
import type {
  GenerateRequest,
  GroundingMetrics,
  HealthResponse,
  HistoryItem,
  PresetProduct,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "";

const INITIAL_FORM: GenerateRequest = {
  title: "",
  features: [""],
  brand: "",
  product_type: "",
  part_number: "",
  model_number: "",
  material: "",
  color: "",
  specs_text: "",
  temperature: 0.0,
  max_tokens: 200,
};

function MetricBar({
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
    <div className="rounded-lg border border-slate-200 bg-slate-50/70 p-3">
      <div className="flex items-center justify-between text-xs font-medium text-slate-600">
        <span>{label}</span>
        <span className="font-semibold text-slate-900">{pct}%</span>
      </div>
      <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
        <div
          className={`h-full rounded-full transition-all duration-300 ${barColor}`}
          style={{ width: `${Math.min(100, Math.max(0, pct))}%` }}
        />
      </div>
      <p className="mt-1.5 text-[11px] text-slate-500">{hint}</p>
    </div>
  );
}

export default function App() {
  const [form, setForm] = useState<GenerateRequest>(INITIAL_FORM);
  const [presets, setPresets] = useState<PresetProduct[]>([]);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [generated, setGenerated] = useState("");
  const [promptUsed, setPromptUsed] = useState("");
  const [metrics, setMetrics] = useState<GroundingMetrics | null>(null);
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);
  const [showPrompt, setShowPrompt] = useState(false);

  useEffect(() => {
    fetch(`${API_BASE}/api/health`)
      .then((r) => r.json())
      .then(setHealth)
      .catch(() => setHealth(null));

    fetch(`${API_BASE}/api/presets`)
      .then((r) => r.json())
      .then((items: PresetProduct[]) => {
        setPresets(items);
        if (items.length > 0) {
          setForm(items[0].payload);
        }
      })
      .catch(() => {});
  }, []);

  const updateField = <K extends keyof GenerateRequest>(
    key: K,
    value: GenerateRequest[K]
  ) => {
    setForm((prev) => ({ ...prev, [key]: value }));
  };

  const updateFeature = (idx: number, value: string) => {
    setForm((prev) => {
      const next = [...prev.features];
      next[idx] = value;
      return { ...prev, features: next };
    });
  };

  const addFeature = () => {
    if (form.features.length >= 10) return;
    setForm((prev) => ({ ...prev, features: [...prev.features, ""] }));
  };

  const removeFeature = (idx: number) => {
    if (form.features.length <= 1) return;
    setForm((prev) => ({
      ...prev,
      features: prev.features.filter((_, i) => i !== idx),
    }));
  };

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    const cleanedFeatures = form.features.map((f) => f.trim()).filter(Boolean);
    if (!form.title.trim() || cleanedFeatures.length === 0) {
      setError("Please enter a product title and at least one feature bullet.");
      return;
    }

    setError("");
    setLoading(true);
    setGenerated("");
    setMetrics(null);
    setPromptUsed("");

    try {
      const res = await fetch(`${API_BASE}/api/generate/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...form, features: cleanedFeatures }),
      });

      if (!res.ok || !res.body) {
        const msg = await res.text();
        throw new Error(msg || `Request failed (${res.status})`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      let accumulated = "";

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
          if (payload.type === "token") {
            accumulated += payload.content;
            setGenerated(accumulated);
          } else if (payload.type === "done") {
            setGenerated(payload.description);
            setPromptUsed(payload.prompt_used);
            setMetrics(payload.metrics);
            setHistory((prev) => [
              {
                id: crypto.randomUUID(),
                title: form.title,
                temperature: form.temperature,
                description: payload.description,
                metrics: payload.metrics,
              },
              ...prev.slice(0, 4),
            ]);
          }
        }
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Generation failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = async () => {
    if (!generated) return;
    await navigator.clipboard.writeText(generated);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-4">
          <div>
            <div className="flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-indigo-600" />
              <h1 className="text-lg font-semibold tracking-tight">
                Qwen3 Product Description Studio
              </h1>
            </div>
            <p className="mt-0.5 text-xs text-slate-500">
              Grounded e-commerce copy generation powered by Qwen3-4B QLoRA with live hallucination auditing
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 font-medium text-slate-700">
              <span
                className={`h-2 w-2 rounded-full ${
                  health ? "bg-emerald-500" : "bg-amber-400"
                }`}
              />
              {health
                ? `Backend: ${health.backend.toUpperCase()} (${health.model_loaded ? "Ready" : "Cold"})`
                : "Connecting API..."}
            </span>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-6">
        {presets.length > 0 && (
          <div className="mb-6 flex flex-wrap items-center gap-2">
            <span className="text-xs font-medium text-slate-500">Test Presets:</span>
            {presets.map((p) => (
              <button
                key={p.id}
                type="button"
                onClick={() => {
                  setForm(p.payload);
                  setError("");
                }}
                className="cursor-pointer rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-medium text-slate-700 transition hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-700"
              >
                {p.label}
              </button>
            ))}
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-12">
          {/* Left Form */}
          <form
            onSubmit={handleGenerate}
            className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-xs lg:col-span-6"
          >
            <div>
              <label className="block text-xs font-semibold text-slate-700">
                Product Title *
              </label>
              <input
                type="text"
                required
                value={form.title}
                onChange={(e) => updateField("title", e.target.value)}
                placeholder="e.g. GE WE11M23 Heating Element Assembly for Electric Dryers"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-xs font-medium text-slate-600">Brand</label>
                <input
                  type="text"
                  value={form.brand}
                  onChange={(e) => updateField("brand", e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600">Category</label>
                <input
                  type="text"
                  value={form.product_type}
                  onChange={(e) => updateField("product_type", e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600">Part Number</label>
                <input
                  type="text"
                  value={form.part_number}
                  onChange={(e) => updateField("part_number", e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600">Model Number</label>
                <input
                  type="text"
                  value={form.model_number}
                  onChange={(e) => updateField("model_number", e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600">Material</label>
                <input
                  type="text"
                  value={form.material}
                  onChange={(e) => updateField("material", e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600">Color / Finish</label>
                <input
                  type="text"
                  value={form.color}
                  onChange={(e) => updateField("color", e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600">
                Technical Specifications
              </label>
              <input
                type="text"
                value={form.specs_text}
                onChange={(e) => updateField("specs_text", e.target.value)}
                placeholder="dimensions: 1.5 x 2.5 x 3.5 inches; weight: 1 pounds"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
              />
            </div>

            <div>
              <div className="flex items-center justify-between">
                <label className="block text-xs font-semibold text-slate-700">
                  Key Feature Bullets *
                </label>
                <button
                  type="button"
                  onClick={addFeature}
                  className="inline-flex cursor-pointer items-center gap-1 text-xs font-medium text-indigo-600 hover:text-indigo-700"
                >
                  <Plus className="h-3.5 w-3.5" /> Add feature
                </button>
              </div>
              <div className="mt-1.5 space-y-2">
                {form.features.map((feat, idx) => (
                  <div key={idx} className="flex items-center gap-2">
                    <input
                      type="text"
                      value={feat}
                      onChange={(e) => updateFeature(idx, e.target.value)}
                      placeholder={`Feature ${idx + 1}`}
                      className="w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm focus:border-indigo-500 focus:outline-none"
                    />
                    {form.features.length > 1 && (
                      <button
                        type="button"
                        onClick={() => removeFeature(idx)}
                        className="cursor-pointer rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-rose-600"
                        aria-label="Remove feature"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-3">
              <div className="flex items-center gap-2 text-xs">
                <span className="font-medium text-slate-600">Decoding:</span>
                <button
                  type="button"
                  onClick={() => updateField("temperature", 0.0)}
                  className={`cursor-pointer rounded-md px-2.5 py-1 font-medium ${
                    form.temperature === 0
                      ? "bg-indigo-600 text-white"
                      : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                  }`}
                >
                  Greedy (0.0)
                </button>
                <button
                  type="button"
                  onClick={() => updateField("temperature", 0.3)}
                  className={`cursor-pointer rounded-md px-2.5 py-1 font-medium ${
                    form.temperature > 0
                      ? "bg-indigo-600 text-white"
                      : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                  }`}
                >
                  Balanced (0.3)
                </button>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="inline-flex cursor-pointer items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-xs transition hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" /> Generating...
                  </>
                ) : (
                  <>
                    <Sparkles className="h-4 w-4" /> Generate Description
                  </>
                )}
              </button>
            </div>

            {error && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                {error}
              </div>
            )}
          </form>

          {/* Right Output & Guardrail Panel */}
          <div className="space-y-4 lg:col-span-6">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-slate-800">
                  Generated Product Description
                </h2>
                <div className="flex items-center gap-2">
                  {metrics && (
                    <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600">
                      {metrics.n_words} words · {metrics.latency_ms} ms
                    </span>
                  )}
                  <button
                    type="button"
                    onClick={handleCopy}
                    disabled={!generated}
                    className="inline-flex cursor-pointer items-center gap-1 rounded-md border border-slate-200 px-2.5 py-1 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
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
                </div>
              </div>

              <div className="mt-3 min-h-36 rounded-lg border border-slate-200 bg-slate-50 p-4 text-sm leading-relaxed text-slate-800">
                {generated ? (
                  generated
                ) : (
                  <span className="text-slate-400">
                    Select a preset or enter product details and click Generate Description.
                  </span>
                )}
              </div>

              {metrics && (
                <div className="mt-4 space-y-3">
                  <div
                    className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-xs font-medium ${
                      metrics.grounding_passed
                        ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                        : "border-amber-200 bg-amber-50 text-amber-800"
                    }`}
                  >
                    {metrics.grounding_passed ? (
                      <>
                        <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                        Grounding Guardrail Passed — numbers &amp; claims verified against inputs
                      </>
                    ) : (
                      <>
                        <AlertTriangle className="h-4 w-4 text-amber-600" />
                        Grounding Warning — output contains tokens or numbers absent from inputs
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

              {promptUsed && (
                <div className="mt-4">
                  <button
                    type="button"
                    onClick={() => setShowPrompt((s) => !s)}
                    className="cursor-pointer text-xs font-medium text-indigo-600 hover:underline"
                  >
                    {showPrompt ? "Hide exact model prompt" : "Inspect exact model prompt"}
                  </button>
                  {showPrompt && (
                    <pre className="mt-2 max-h-48 overflow-auto rounded-lg bg-slate-900 p-3 text-[11px] text-slate-100">
                      {promptUsed}
                    </pre>
                  )}
                </div>
              )}
            </div>

            {history.length > 0 && (
              <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Recent Generations
                </h3>
                <div className="mt-2.5 space-y-2.5">
                  {history.map((item) => (
                    <div
                      key={item.id}
                      className="rounded-lg border border-slate-100 bg-slate-50 p-3 text-xs"
                    >
                      <div className="flex items-center justify-between gap-2 font-medium text-slate-700">
                        <span className="truncate">{item.title}</span>
                        <span className="shrink-0 text-[11px] text-slate-500">
                          T={item.temperature} · Num {Math.round(item.metrics.num_ground * 100)}%
                        </span>
                      </div>
                      <p className="mt-1 line-clamp-2 text-slate-600">{item.description}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
