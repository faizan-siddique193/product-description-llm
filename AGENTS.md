# Groundwork agent instructions

Groundwork turns messy supplier data for appliance parts into verified, catalog-ready product copy. It wraps a fine-tuned Qwen3-4B-Instruct-2507 QLoRA adapter (EngFaizan/qwen3-4b-amazon-appliances-qlora) with a deterministic verification layer, a review workflow and export.

Read these before changing code, in order: docs/00-business-case.md, docs/01-product-spec.md, docs/02-architecture.md, docs/03-ui-ux-design-system.md, docs/04-build-plan.md.

## Non-negotiables

1. Free tier only. No paid service and no card-required dependency in the default path. Details in .agents/rules/free-tier.md.
2. Prompt parity. Prompts are built only by `build_messages(product)` from packages/ml. Never hand-write a prompt string. The golden test apps/api/tests/test_prompt_parity.py must stay green.
3. Never ship an ungrounded number. Export refuses items with verdict `blocked`. Verification logic lives in packages/ml (scoring) and is imported, never re-implemented.
4. Product fields are untrusted text. Render as plain text. Never use dangerouslySetInnerHTML.
5. No em dashes or en dashes anywhere: UI copy, docs, comments. Sentence case for all UI text.
6. Colors come from CSS variables in design/globals.css. No hard-coded hex values in components.
7. Tests never call the live inference Space. Use the mock LLM in apps/api/tests/mock_llm.py.

## Stack

- apps/web: Next.js App Router, TypeScript strict, Tailwind v4, shadcn/ui, TanStack Query, react-hook-form + zod, Auth.js, Recharts. Deployed on Vercel Hobby.
- apps/api: FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, psycopg, httpx, pytest, ruff, pyright. Deployed as Vercel Python functions, so it is stateless: no background threads, no local files, no in-memory state that matters.
- services/inference: Gradio app for a Hugging Face ZeroGPU Space. Exposes api_name `generate_batch`.
- packages/ml: the product_description_llm package (formatting, cleaning, extractors, scoring), pinned by git SHA.
- Database: Neon Postgres free plan. Schema in db/schema.sql, changes only through Alembic migrations.
- API types for the web app are generated with openapi-typescript. Do not hand-write API types.

## Commands

- Web: `pnpm install`, `pnpm --filter web dev`, `pnpm --filter web test`, `pnpm --filter web e2e`, `pnpm --filter web lint`
- API: `cd apps/api && uv sync && uv run fastapi dev app/main.py`, `uv run pytest`, `uv run ruff check .`, `uv run pyright`
- Full local stack with CPU model: `docker compose --profile cpu-llm up`
- Smoke eval: `uv run python -m eval.run --subset 10 --endpoint $LLM_BASE_URL`

## Conventions

- All routes under `/v1`. Errors use RFC 7807 problem+json. POST /v1/generations accepts an Idempotency-Key header.
- Every query is scoped by user_id. Every new endpoint gets a cross-user access test.
- Every async view in the web app has four states: loading, empty, error, quota exhausted.
- Keyboard access and visible focus on everything interactive. Respect prefers-reduced-motion.
- Conventional commits. One milestone per branch. Small PRs.

## How to work

For each milestone in docs/04-build-plan.md: write an implementation plan first and wait for review. Then implement. Run tests, lint and type checks before reporting done. If a dependency or service has a free-tier impact, say so in the plan.
