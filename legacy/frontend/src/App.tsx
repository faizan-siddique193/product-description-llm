import { useCallback, useEffect, useRef, useState } from "react";
import { FileSpreadsheet, Moon, ShieldCheck, Sparkles, Sun } from "lucide-react";
import { BatchPanel } from "./components/BatchPanel";
import { OutputPanel } from "./components/OutputPanel";
import { ProductForm } from "./components/ProductForm";
import { SidebarRail } from "./components/SidebarRail";
import type {
  AppMode,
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

export default function App() {
  const [mode, setMode] = useState<AppMode>("studio");
  const [form, setForm] = useState<GenerateRequest>(INITIAL_FORM);
  const [draftText, setDraftText] = useState("");
  const [auditInputText, setAuditInputText] = useState("");
  const [presets, setPresets] = useState<PresetProduct[]>([]);
  const [activePresetId, setActivePresetId] = useState<string | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [generated, setGenerated] = useState("");
  const [editedText, setEditedText] = useState<string | null>(null);
  const [promptUsed, setPromptUsed] = useState("");
  const [metrics, setMetrics] = useState<GroundingMetrics | null>(null);
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [diffBaselineItem, setDiffBaselineItem] = useState<HistoryItem | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [darkMode, setDarkMode] = useState(false);

  const abortRef = useRef<AbortController | null>(null);

  useEffect(() => {
    document.documentElement.classList.toggle("dark", darkMode);
  }, [darkMode]);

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
          setActivePresetId(items[0].id);
        }
      })
      .catch(() => {});
  }, []);

  const updateField = <K extends keyof GenerateRequest>(
    key: K,
    value: GenerateRequest[K]
  ) => {
    setActivePresetId(null);
    setForm((prev) => ({ ...prev, [key]: value }));
  };

  const runGeneration = useCallback(async () => {
    const cleanedFeatures = form.features.map((f) => f.trim()).filter(Boolean);
    if (!form.title.trim() || cleanedFeatures.length === 0) {
      setError("Please enter a product title and at least one feature bullet.");
      return;
    }

    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setError("");
    setLoading(true);
    setGenerated("");
    setEditedText(null);
    setMetrics(null);
    setPromptUsed("");

    const snapshot: GenerateRequest = { ...form, features: cleanedFeatures };

    try {
      const res = await fetch(`${API_BASE}/api/generate/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(snapshot),
        signal: controller.signal,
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
                title: snapshot.title,
                temperature: snapshot.temperature,
                description: payload.description,
                promptUsed: payload.prompt_used,
                metrics: payload.metrics,
                formSnapshot: snapshot,
              },
              ...prev.slice(0, 5),
            ]);
          }
        }
      }
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        setError(err instanceof Error ? err.message : "Generation failed.");
      }
    } finally {
      setLoading(false);
    }
  }, [form]);

  const runExistingAudit = async () => {
    const cleanedFeatures = form.features.map((f) => f.trim()).filter(Boolean);
    if (!form.title.trim() || cleanedFeatures.length === 0 || !auditInputText.trim()) {
      setError("Enter product title, at least one feature, and the existing listing description to audit.");
      return;
    }

    setError("");
    setLoading(true);
    setEditedText(null);
    try {
      const res = await fetch(`${API_BASE}/api/audit`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          ...form,
          features: cleanedFeatures,
          description: auditInputText.trim(),
        }),
      });
      if (!res.ok) {
        throw new Error((await res.text()) || `Audit failed (${res.status})`);
      }
      const data = await res.json();
      setGenerated(data.description);
      setPromptUsed(data.prompt_used);
      setMetrics(data.metrics);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Audit failed.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && !loading && mode === "studio") {
        e.preventDefault();
        runGeneration();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [runGeneration, loading, mode]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (mode === "audit") {
      runExistingAudit();
    } else {
      runGeneration();
    }
  };

  const handleStop = () => {
    abortRef.current?.abort();
    setLoading(false);
  };

  const handleReset = () => {
    setForm(INITIAL_FORM);
    setDraftText("");
    setAuditInputText("");
    setActivePresetId(null);
    setGenerated("");
    setEditedText(null);
    setMetrics(null);
    setPromptUsed("");
    setError("");
  };

  const handleSelectPreset = (preset: PresetProduct) => {
    setForm(preset.payload);
    setActivePresetId(preset.id);
    setError("");
  };

  const handleRestoreHistory = (item: HistoryItem) => {
    setForm(item.formSnapshot);
    setGenerated(item.description);
    setEditedText(null);
    setPromptUsed(item.promptUsed);
    setMetrics(item.metrics);
    setActivePresetId(null);
    setError("");
  };

  const handleToggleDiffBaseline = (item: HistoryItem) => {
    setDiffBaselineItem((prev) => (prev?.id === item.id ? null : item));
  };

  const activeDiffBaseline = diffBaselineItem ? diffBaselineItem.description : draftText;
  const activeDiffLabel = diffBaselineItem
    ? `Run (T=${diffBaselineItem.temperature.toFixed(1)}, ${diffBaselineItem.metrics.n_words}w)`
    : "Baseline / Existing Draft";

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      <header className="border-b border-slate-200 bg-white/90 backdrop-blur dark:border-slate-800 dark:bg-slate-900/90">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-5 py-3.5">
          <div>
            <div className="flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
              <h1 className="text-base font-semibold tracking-tight sm:text-lg">
                Qwen3 Marketplace Compliance &amp; Copy Gatekeeper
              </h1>
            </div>
            <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
              Spec-locked QLoRA generation · Auto-repair guardrail · Policy linter · Bulk CSV audit
            </p>
          </div>

          {/* Mode Switcher */}
          <div className="flex items-center gap-1 rounded-xl bg-slate-100 p-1 text-xs dark:bg-slate-800">
            {[
              { id: "studio" as const, label: "Single SKU Studio", icon: Sparkles },
              { id: "audit" as const, label: "Audit Existing Listing", icon: ShieldCheck },
              { id: "batch" as const, label: "Batch CSV Audit", icon: FileSpreadsheet },
            ].map(({ id, label, icon: Icon }) => (
              <button
                key={id}
                type="button"
                onClick={() => {
                  setMode(id);
                  setError("");
                }}
                className={`inline-flex cursor-pointer items-center gap-1.5 rounded-lg px-3 py-1.5 font-medium transition ${
                  mode === id
                    ? "bg-white text-indigo-600 shadow-xs dark:bg-slate-900 dark:text-indigo-400"
                    : "text-slate-600 hover:text-slate-900 dark:text-slate-300"
                }`}
              >
                <Icon className="h-3.5 w-3.5" /> {label}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-2 text-xs">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 font-medium text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200">
              <span
                className={`h-2 w-2 rounded-full ${
                  health ? "bg-emerald-500" : "bg-amber-400"
                }`}
              />
              {health
                ? `${health.backend.toUpperCase()} (${health.model_loaded ? "Ready" : "Cold"})`
                : "Connecting API..."}
            </span>
            <button
              type="button"
              onClick={() => setDarkMode((d) => !d)}
              className="inline-flex cursor-pointer items-center justify-center rounded-full border border-slate-200 bg-white p-2 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
              aria-label="Toggle theme"
            >
              {darkMode ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-5 py-5">
        {mode === "batch" ? (
          <BatchPanel />
        ) : (
          <div className="grid gap-5 lg:grid-cols-12">
            <div className="min-w-0 lg:col-span-3">
              <SidebarRail
                presets={presets}
                activePresetId={activePresetId}
                history={history}
                diffBaselineId={diffBaselineItem?.id ?? null}
                onSelectPreset={handleSelectPreset}
                onRestoreHistory={handleRestoreHistory}
                onToggleDiffBaseline={handleToggleDiffBaseline}
              />
            </div>

            <div className="min-w-0 space-y-4 lg:col-span-5">
              {mode === "audit" && (
                <div className="rounded-2xl border border-indigo-200 bg-white p-4 shadow-xs dark:border-indigo-900 dark:bg-slate-900">
                  <div className="flex items-center justify-between">
                    <label className="text-xs font-semibold text-indigo-700 dark:text-indigo-300">
                      Existing Listing Description to Audit *
                    </label>
                    <button
                      type="button"
                      onClick={() =>
                        setAuditInputText(
                          "Best seller! 100% safe silicone bracket with lifetime warranty. Fits 2-Inch filters. Contact us for details."
                        )
                      }
                      className="cursor-pointer text-[11px] font-medium text-indigo-600 hover:underline dark:text-indigo-400"
                    >
                      Load risky sample
                    </button>
                  </div>
                  <textarea
                    rows={3}
                    value={auditInputText}
                    onChange={(e) => setAuditInputText(e.target.value)}
                    placeholder="Paste an existing Amazon or Shopify description here to audit against your specs and marketplace rules..."
                    className="mt-2 w-full rounded-lg border border-slate-300 bg-slate-50 p-2.5 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-slate-100"
                  />
                  <button
                    type="button"
                    onClick={runExistingAudit}
                    disabled={loading}
                    className="mt-2 inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
                  >
                    <ShieldCheck className="h-3.5 w-3.5" /> Run Gatekeeper Audit
                  </button>
                </div>
              )}

              <ProductForm
                form={form}
                draftText={draftText}
                loading={loading}
                error={error}
                submitLabel={mode === "audit" ? "Run Gatekeeper Audit" : "Generate Description"}
                onChange={updateField}
                onDraftChange={setDraftText}
                onReset={handleReset}
                onSubmit={handleSubmit}
                onStop={handleStop}
              />
            </div>

            <div className="min-w-0 lg:col-span-4">
              <OutputPanel
                form={form}
                generated={generated}
                editedText={editedText}
                diffBaseline={activeDiffBaseline}
                diffBaselineLabel={activeDiffLabel}
                loading={loading}
                metrics={metrics}
                promptUsed={promptUsed}
                onEditText={setEditedText}
              />
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
