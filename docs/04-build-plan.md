# 04 Build plan

Estimate: about 4 weeks at 10 to 15 hours a week. Treat it as a guess and adjust after phase 0. Each phase ends with something you can demo and commit.

## How to run each phase in Antigravity

1. Open the repo with AGENTS.md at the root so the rules load.
2. Paste the phase prompt below. Ask for an implementation plan first and review it.
3. Approve the plan, let the agent implement, then run the checks yourself.
4. Commit on a branch named after the phase and open a PR to yourself. Merge when CI is green.

Once the OpenAPI file is committed (phase 1), frontend and backend tasks can run in parallel agents.

## Phase 0: model packaging and serving (2 to 4 days)

Goal: the model is servable for free, with a measured quality table.

Tasks
- Merge the adapter into the bf16 base and push the merged model to the Hub.
- Convert to GGUF Q8_0 and Q4_K_M and push.
- Refactor `formatting.py` to expose `build_messages(product)`; keep `render_chat_example` calling it.
- Build the ZeroGPU Space with `generate_batch` (docs/02 sketch). Set hardware to ZeroGPU.
- Evaluate adapter, merged and GGUF variants; fill the fidelity table.
- Write the golden parity test with 20 fixtures.

Done when: the Space returns 8 descriptions in one call; the fidelity table has numbers; the parity test passes; you can run a GGUF locally with llama.cpp.

Antigravity prompt
```
Read AGENTS.md and docs/02-architecture.md. Create services/inference with the Gradio ZeroGPU app from the reference sketch, a requirements.txt pinned to the versions I give you, and a README with deploy steps. Add packages/ml/build_messages.py by refactoring formatting.py without changing rendered output, plus tests/test_prompt_parity.py with 20 fixtures. Do not call any live service in tests. Plan first.
```

## Phase 1: walking skeleton (about 1 week)

Goal: sample catalog to one approved item, end to end, on deployed infrastructure.

Tasks
- Monorepo scaffold, CI, Vercel projects for web and api, Neon database, Alembic with db/schema.sql.
- API: guest auth, /imports/sample, /items, /generations with cache and quota ledger, verification engine with trace, mock LLM, health routes.
- Web: app shell with tokens from design/globals.css, landing page with real example, review workspace v1 (queue, source, draft with trace, approve and reject).
- Precompute the 25-item sample catalog from the held-out test split with your existing outputs and store as seed data.
- OpenAPI export and generated TypeScript types.

Done when: a stranger can open the deployed URL, click "Try the sample catalog", hover a number and see its source, approve an item. CI is green. IDOR tests exist.

Antigravity prompt
```
Implement phase 1 from docs/04-build-plan.md using docs/01-product-spec.md (F1, F3, F4, F5) and docs/02-architecture.md. Backend first: schemas, routes, verification engine importing packages/ml scoring, quota ledger, mock LLM, tests including cross-user access. Then commit the OpenAPI file and build the web app using design/globals.css and docs/03-ui-ux-design-system.md. Plan first, wait for my review.
```

## Phase 2: real workflow (about 1 week)

Goal: import your own CSV, generate live, review, export.

Tasks
- CSV import with column auto-detect, mapping UI, readiness scoring with fix hints, inline edit.
- Live generation through the Space with client-driven batching, progress with the stripe sweep, cold-start and quota states.
- Review actions: edit with re-verify, regenerate, override with reason, undo.
- Export: generic CSV with gating and formula injection protection; feedback JSONL.
- Keyboard map and help dialog.

Done when: a 100-row messy CSV goes from upload to export; blocked items never export; keyboard-only review works; quota exhaustion degrades gracefully (simulate with a zero budget).

Antigravity prompt
```
Implement phase 2: F2, F3 live path, F5 edit and override, F6 generic export and F10. Follow the states catalog in docs/03. Add Playwright tests for import to export with the mock LLM and an axe check on the review page. Plan first.
```

## Phase 3: proof and polish (about 1 week)

Goal: the parts that make a recruiter trust the project.

Tasks
- Model page: model card, funnel chart, eval explorer from eval/results JSON, failure analysis for the 8 failing products, serving fidelity table, compare view.
- Insights page: counts, block reasons, edit ratio, ROI calculator.
- Public status page from /status.
- Auth.js sign-in (GitHub and Google), API keys, public API docs with curl examples.
- Dark mode check, contrast check, mobile layout, empty and error states audit.
- Sentry, keepalive and purge workflows, release workflow with CPU smoke eval.
- docker compose with the cpu-llm profile.

Done when: all P0 and P1 acceptance criteria in docs/01 pass; Lighthouse accessibility score above 95 on main pages; `docker compose --profile cpu-llm up` runs the whole product locally.

Antigravity prompt
```
Implement phase 3 from docs/04-build-plan.md. Build the Model page from eval/results JSON (schema in eval/README.md), the Insights page, status page, Auth.js sign-in with the BFF JWT flow from docs/02, API keys, and the GitHub workflows. Then run an accessibility and contrast audit against docs/03 and fix findings. Plan first.
```

## Phase 4: launch assets (2 to 3 days)

- Run the validation test with 3 to 5 people; record results.
- Write the README, case study, 8 ADRs, record the 2-minute demo, add a GIF to the README.
- Pin the repo, add topics, create a v1.0 release with notes.
- Follow docs/05-recruiter-playbook.md.

Done when: the README top screen has live link, video, results table and honest limitations; a stranger can run the project in one command.

## Cut line if time runs short

Drop in this order: Shopify template, API keys UI, compare view, bring your own endpoint, Insights charts (keep the ROI calculator), Google sign-in. Never drop: guest sample catalog, trace, verification engine, review workspace, Model page, tests, README.

## Risk register

| Risk | Early signal | Response |
|---|---|---|
| ZeroGPU quota too small for demos | Quota meter hits zero in a day | Lower per-visitor caps, rely on precomputed sample, record a live video, offer local mode |
| Merged or quantized model loses grounding | Fidelity table shows perfect-number rate drops more than 1 point | Serve the merged bf16 model on the Space and keep GGUF for local only |
| Vercel cold starts or bundle size | Deploy fails or first call is slow | Keep API dependencies light, import only the scoring module from packages/ml |
| Neon compute hours | Dashboard shows rapid CU-hour use | Reduce polling, cache reads, avoid chatty queries |
| Scope creep | Phase slips by more than 30 percent | Apply the cut line |
