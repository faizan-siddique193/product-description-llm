# 05 Recruiter playbook

Recruiters and hiring managers look for four things in a portfolio project: a real problem, evidence it works, engineering maturity, and honest judgment. This project already has the model results. The playbook makes the rest visible.

## What reviewers check in the first two minutes

| They look at | You show |
|---|---|
| README top screen | One-line problem, live demo link, 2-minute video, results table |
| Live demo | Works without signup, loads fast, shows the trace interaction |
| Repo | Clean structure, CI badge, tests, ADRs, no secrets, clear commits |
| Results | Numbers with n, caveats, and the failure analysis |
| Judgment | Limitations section, free-tier trade-offs, what you would do next |

## README skeleton

1. Title, one-line value statement, badges (CI, license), buttons for live demo and video.
2. The problem in three sentences with the base-model example: 12-7/8 became 12.38.
3. Screenshot or GIF of the review workspace with trace.
4. Results table:
   - Model on 316 held-out products: number grounding 0.9951, perfect numbers 97.5 percent, word grounding 0.9486.
   - Base vs tuned on 50 products: perfect numbers 88.0 percent to 100 percent.
   - Serving fidelity: fill in after phase 0.
   - Product: verified rate, blocked precision, review time vs manual (n = [fill in]).
5. How it works: the Mermaid diagram from docs/02.
6. What I built, grouped by skill: data curation, fine-tuning, evaluation, serving, backend, frontend, testing, delivery.
7. Decisions and trade-offs: links to ADRs.
8. Limitations, said plainly: appliance parts only, 8 of 316 failures, small free quota, copy-heavy outputs.
9. Run it yourself: `docker compose --profile cpu-llm up`.
10. About me and contact.

## Two-minute demo script

| Time | Say and show |
|---|---|
| 0:00 | "Sellers of appliance parts lose money when a listing has a wrong dimension. General chatbots do that." Show the base model turning 12-7/8 into 12.38 |
| 0:15 | Open the app, click Try the sample catalog |
| 0:25 | Review workspace. Hover a number: the source field lights up |
| 0:40 | Open a blocked item. "The model wrote a number that is not in the source. Groundwork blocked it." Fix and re-verify |
| 1:00 | Approve with the keyboard, then export. Show that blocked items are left out |
| 1:15 | Model page: 316 products, 97.5 percent perfect numbers, the 8 failures listed openly |
| 1:35 | Serving table: merged and GGUF variants, what each costs in quality |
| 1:50 | "Runs on free infrastructure. One command to run locally." |

## Resume bullets (fill the brackets with measured values)

- Fine-tuned Qwen3-4B with 4-bit QLoRA on 3,155 curated appliance listings (from 94,327 raw records), raising perfect numeric grounding from 88.0 percent to 100 percent on 50 held-out products (97.5 percent across all 316).
- Built Groundwork, a full-stack catalog tool (Next.js, FastAPI, Postgres) with a deterministic verification layer that traces every number in generated copy to its source and blocks unsupported output from export.
- Benchmarked adapter, merged bf16 and GGUF serving variants on 316 products and shipped [variant] with [x] percent size reduction and [y] point change in perfect-number rate.
- Designed for zero cost: batched inference on a free GPU quota, request caching and a quota ledger, and a client-driven batch pipeline on serverless hosting.
- Validated with [n] sellers: review was [x] times faster than writing from scratch, with [y] percent median edit rate.
- Shipped CI with prompt-parity, authorization and accessibility tests; [z] percent test coverage.

Use only the measured ones. Delete any bullet you cannot back up.

## LinkedIn post outline

1. Hook: the specific failure (12-7/8 became 12.38).
2. What you built in two sentences.
3. One screenshot of the trace.
4. Three numbers: 97.5 percent perfect numbers on 316 products, the 8 failures you published, zero dollars to run.
5. One lesson (for example: the benchmark on 50 products looked better than the full test, so you headlined the full test).
6. Link to demo and repo. Ask for feedback from people who sell parts.

## Repo hygiene checklist

- Public repo, MIT license, topics: llm, fine-tuning, qlora, nextjs, fastapi, e-commerce, mlops.
- Pin the repo on your GitHub profile and link it on the portfolio site and resume.
- v1.0 release with notes and the model versions used.
- docs/adr with eight short ADRs, docs/case-study.md with the validation results.
- Issues for known limitations, labelled "good first issue" where honest.
- No secrets, `.env.example` only, Dependabot on.
- Hugging Face model cards for adapter, merged and GGUF repos linking back to the app.

## Interview questions to prepare

1. Why fine-tune a 4B model instead of calling a hosted frontier model? Answer with cost, privacy, controllability, and the measured numbers. Admit where a larger model could be better and say how you would test it.
2. How do you know it does not hallucinate? You do not trust the model: a deterministic verifier checks every number and identifier, and you measured blocked precision.
3. What failed? The 8 of 316 products, the gap between the 50-product and full-test numbers, and what the fidelity study showed.
4. Why does the verifier not use another LLM? Determinism, cost, testability, speed.
5. How did you serve it for free? ZeroGPU Space, batching, quota ledger, caching, local GGUF mode, precomputed sample. Name the trade-offs.
6. How would you scale it? Dedicated GPU endpoint with vLLM, a worker queue, move to Postgres on a paid tier, per-tenant quotas, evaluation gates in CI.
7. How do you prevent regressions when you change the model? Parity test, golden set, release smoke eval, versioned results.
8. What would you build next? Compatibility extraction with the same verification approach, active learning from approved edits, more categories.
9. What did the user tests show? Share the real numbers and one surprising comment.
10. What is the security story? Internal JWT, hashed API keys, per-user scoping with IDOR tests, CSV injection, untrusted text rendering, secrets handling.
