import { useCallback, useEffect, useRef, useState } from "react";
import { Moon, Sparkles, Sun } from "lucide-react";
import { HistoryPanel } from "./components/HistoryPanel";
import { OutputPanel } from "./components/OutputPanel";
import { ProductForm } from "./components/ProductForm";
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

export default function App() {
  const [form, setForm] = useState<GenerateRequest>(INITIAL_FORM);
  const [presets, setPresets] = useState<PresetProduct[]>([]);
  const [activePresetId, setActivePresetId] = useState<string | null>(null);
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [generated, setGenerated] = useState("");
  const [promptUsed, setPromptUsed] = useState("");
  const [metrics, setMetrics] = useState<GroundingMetrics | null>(null);
  const [history, setHistory] = useState<HistoryItem[]>([]);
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

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && !loading) {
        e.preventDefault();
        runGeneration();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [runGeneration, loading]);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    runGeneration();
  };

  const handleStop = () => {
    abortRef.current?.abort();
    setLoading(false);
  };

  const handleReset = () => {
    setForm(INITIAL_FORM);
    setActivePresetId(null);
    setGenerated("");
    setMetrics(null);
    setPromptUsed("");
    setError("");
  };

  const handleRestoreHistory = (item: HistoryItem) => {
    setForm(item.formSnapshot);
    setGenerated(item.description);
    setPromptUsed(item.promptUsed);
    setMetrics(item.metrics);
    setActivePresetId(null);
    setError("");
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      <header className="border-b border-slate-200 bg-white/90 backdrop-blur dark:border-slate-800 dark:bg-slate-900/90">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-4">
          <div>
            <div className="flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
              <h1 className="text-lg font-semibold tracking-tight">
                Qwen3 Product Description Studio
              </h1>
            </div>
            <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
              Grounded copywriting with Qwen3-4B QLoRA · Real-time Grounding X-Ray &amp; Listing Preview
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <span className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-slate-50 px-3 py-1 font-medium text-slate-700 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200">
              <span
                className={`h-2 w-2 rounded-full ${
                  health ? "bg-emerald-500" : "bg-amber-400"
                }`}
              />
              {health
                ? `Backend: ${health.backend.toUpperCase()} (${health.model_loaded ? "Ready" : "Cold"})`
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

      <main className="mx-auto max-w-6xl px-6 py-6">
        {presets.length > 0 && (
          <div className="mb-5 flex flex-wrap items-center gap-2">
            <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
              Test Presets:
            </span>
            {presets.map((p) => {
              const isActive = activePresetId === p.id;
              return (
                <button
                  key={p.id}
                  type="button"
                  onClick={() => {
                    setForm(p.payload);
                    setActivePresetId(p.id);
                    setError("");
                  }}
                  className={`cursor-pointer rounded-full border px-3 py-1 text-xs font-medium transition ${
                    isActive
                      ? "border-indigo-600 bg-indigo-600 text-white"
                      : "border-slate-200 bg-white text-slate-700 hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300 dark:hover:border-indigo-500"
                  }`}
                >
                  {p.label}
                </button>
              );
            })}
          </div>
        )}

        <div className="grid gap-6 lg:grid-cols-12">
          <div className="lg:col-span-6">
            <ProductForm
              form={form}
              loading={loading}
              error={error}
              onChange={updateField}
              onReset={handleReset}
              onSubmit={handleSubmit}
              onStop={handleStop}
            />
          </div>

          <div className="space-y-4 lg:col-span-6">
            <OutputPanel
              form={form}
              generated={generated}
              loading={loading}
              metrics={metrics}
              promptUsed={promptUsed}
            />
            <HistoryPanel items={history} onRestore={handleRestoreHistory} />
          </div>
        </div>
      </main>
    </div>
  );
}
