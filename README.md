# Product Description LLM

Verified product copy for appliance parts catalogs. Groundwork wraps a fine-tuned `Qwen/Qwen3-4B-Instruct-2507` QLoRA adapter (`EngFaizan/qwen3-4b-amazon-appliances-qlora`) with deterministic numeric/term verification, a keyboard-driven review workflow, and gated catalog export.

## Monorepo Layout

- `apps/web`: Next.js App Router frontend (Phase 1)
- `apps/api`: FastAPI stateless backend and verification tests
- `services/inference`: Gradio ZeroGPU inference Space with CPU-only local mode
- `packages/ml`: Installable `product_description_llm` ML package (curation, `build_messages`, scoring, evaluator)
- `eval`: Model merging, GGUF quantization, and 316-product evaluation scripts
- `docs`: Business case, product spec, architecture, design system, build plan, and recruiter playbook
- `design`: Tailwind v4 + shadcn/ui tokens (`globals.css`)
- `db`: Reference Neon Postgres schema (`schema.sql`)

## Quick Links

- [Agent Rules](AGENTS.md)
- [Architecture](docs/02-architecture.md)
- [Build Plan](docs/04-build-plan.md)
- [Eval Schema](eval/README.md)
