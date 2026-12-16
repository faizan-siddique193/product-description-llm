# 02 Architecture (free tier)

Everything here runs at zero cost. Facts about free plans were checked in December 2026. Plans change, so re-check the linked limits before launch.

## Free services and the limits to design around

| Layer | Service | Limit that shapes the design | Status |
|---|---|---|---|
| Web and API hosting | Vercel Hobby | Python functions: 500 MB uncompressed bundle, 300 s max duration, 2 GB memory. No background workers. Hobby terms are for personal, non-commercial use | checked |
| Database | Neon Free | 1 GB storage, 100 CU-hours per month, scales to zero after 5 minutes, wakes in a few hundred ms, no card | checked |
| Inference | Hugging Face ZeroGPU Space (Gradio) | Free personal accounts can host up to 2 Gradio Spaces on ZeroGPU. Daily GPU quota belongs to the calling account: roughly 3.5 to 5 minutes for a free account (docs show both numbers), 2 minutes unauthenticated | checked |
| Inference (not usable) | Free CPU Docker Space | Creating Docker Spaces now needs a paid plan. Do not plan on it | checked |
| Local inference | llama.cpp with a GGUF file, Docker | Your own machine. CPU speed is low, good for dev, tests and live interview demos | free |
| Optional GPU | Modal Starter | Monthly credits, reported to need a payment method for the full amount. Not in the default path | optional |
| Auth | Auth.js with GitHub and Google OAuth | Free | known |
| CI | GitHub Actions on a public repo | Free minutes for public repos. Scheduled workflows pause after 60 days without repo activity | known |
| Errors | Sentry free plan | Small event quota | known |
| Fonts | Google Fonts via next/font | Free | known |

Keep-alive: a scheduled GitHub Action pings the API health route and the Space info route every 12 hours. The Space sleeps after 48 hours without traffic on free hardware.

## System diagram

```mermaid
flowchart LR
  B[Browser] -->|session cookie| W[Next.js on Vercel]
  W -->|short-lived internal JWT| A[FastAPI on Vercel]
  K[API key clients] -->|Bearer key| A
  A --> D[(Neon Postgres)]
  A -->|gradio_client + HF token| S[ZeroGPU Space: merged model]
  A -.->|OpenAI-compatible, local mode| L[llama.cpp GGUF]
  G[GitHub Actions] -->|keep-alive, purge| A
```

## Components

### Web (apps/web)
Next.js App Router. The browser talks only to Next route handlers (BFF). The BFF checks the Auth.js session, signs a 60-second HS256 JWT with `INTERNAL_JWT_SECRET` containing sub, email and is_guest, and forwards to the API. Guest sessions are real users with `is_guest = true`, created on first "Try the sample catalog".

### API (apps/api)
FastAPI, stateless. Modules: `core` (config, security, errors, logging), `api/v1` (routes), `services` (generation, verification, readiness, export, quota, cache), `models`, `schemas`, `db`.
Database access uses SQLAlchemy with NullPool and Neon's pooled connection string, because serverless instances should not hold connections.

### Inference Space (services/inference)
Gradio app on ZeroGPU. It loads the merged model, builds prompts with `build_messages`, and exposes one endpoint that accepts up to 8 products per call. Batching matters: GPU time is the scarce resource and each ZeroGPU call has allocation overhead.

```python
# services/inference/app.py (reference sketch)
import json, os, torch, spaces, gradio as gr
from transformers import AutoModelForCausalLM, AutoTokenizer
from product_description_llm.formatting import build_messages

MODEL_ID = os.environ["MODEL_ID"]           # for example EngFaizan/qwen3-4b-appliance-desc-merged
tok = AutoTokenizer.from_pretrained(MODEL_ID, padding_side="left")
model = AutoModelForCausalLM.from_pretrained(MODEL_ID, torch_dtype=torch.bfloat16).to("cuda")  # ZeroGPU pattern

@spaces.GPU(duration=60)
def generate_batch(products_json: str, mode: str = "precise") -> str:
    products = json.loads(products_json)[:8]
    prompts = [tok.apply_chat_template(build_messages(p), tokenize=False, add_generation_prompt=True) for p in products]
    enc = tok(prompts, return_tensors="pt", padding=True, truncation=True, max_length=1024).to("cuda")
    kw = dict(max_new_tokens=256, do_sample=False) if mode == "precise" else dict(max_new_tokens=256, do_sample=True, temperature=0.3, top_p=0.9)
    with torch.no_grad():
        out = model.generate(**enc, pad_token_id=tok.pad_token_id, **kw)
    texts = tok.batch_decode(out[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
    return json.dumps([t.strip() for t in texts])

gr.Interface(fn=generate_batch, inputs=[gr.Textbox(), gr.Textbox(value="precise")], outputs=gr.Textbox(), api_name="generate_batch").launch()
```

Requirements: a recent transformers (Qwen3 needs 4.51 or newer), spaces, gradio, and packages/ml installed from a pinned git SHA. Set the Space hardware to ZeroGPU in settings. Confirm the exact decorator and hardware options against the current Spaces ZeroGPU docs.

The API calls it with `gradio_client.Client(HF_SPACE_ID, token=HF_TOKEN)`, so the quota used is that of the account that owns the token. A second code path, `LLM_BACKEND=openai_compat`, calls a local llama.cpp server for development, tests and live demos.

## Model packaging and the serving fidelity study

The adapter was trained against a 4-bit base. Serving a merged bf16 model or a GGUF quantization changes numerics slightly. Measure it, and publish the table. This is a strong portfolio artifact.

Steps (Colab or Kaggle, free):
1. Merge: load Qwen/Qwen3-4B-Instruct-2507 in bf16, `PeftModel.from_pretrained(base, adapter_id)`, `merge_and_unload()`, save, push to `EngFaizan/qwen3-4b-appliance-desc-merged`.
2. GGUF: with llama.cpp, `convert_hf_to_gguf.py merged --outtype f16`, then `llama-quantize` to Q8_0 and Q4_K_M. Push GGUF files to a Hub model repo.
3. Evaluate each variant on all 316 test products with the same evaluator. For the CPU GGUF variants, run on a Kaggle GPU build of llama.cpp or use a 50-product subset on CPU.

| Variant | Runtime | Size | Word grounding | Number grounding | Perfect numbers | ROUGE-L | Tokens/s |
|---|---|---|---|---|---|---|---|
| Adapter on 4-bit base (existing) | transformers + bitsandbytes | about 2.5 GB | 0.9486 | 0.9951 | 97.5 percent | 0.4651 | measure |
| Merged bf16 | transformers | about 8 GB | fill in | fill in | fill in | fill in | fill in |
| GGUF Q8_0 | llama.cpp | about 4.3 GB | fill in | fill in | fill in | fill in | fill in |
| GGUF Q4_K_M | llama.cpp | about 2.5 GB | fill in | fill in | fill in | fill in | fill in |

Ship the smallest variant that keeps perfect-number rate within about 1 point of the adapter. Record the decision in an ADR.

## Generation pipeline (POST /v1/generations)

1. Authenticate (internal JWT or API key). Resolve user.
2. Validate `ProductInput` list (1 to 8) and normalize with packages/ml cleaning.
3. For each product compute `input_hash`. Look up `gen_cache` by (hash, model_version, mode). Hits skip the GPU.
4. For misses, check quota: per-scope daily calls and the global GPU-seconds budget in `quota_ledger`. If exhausted, return 429 problem+json with `reset_at` and `fallback: "sample_catalog"`.
5. Call the inference backend once with all misses.
6. Clean output (strip Markdown, collapse whitespace). Run verification (V1 to V4) and build the trace.
7. If verdict is blocked or review and quota allows, retry once in varied mode, keep the better result.
8. Persist generations, update cache and quota_ledger, set item status. Return results with verdict, metrics, trace, latency and `from_cache`.

Idempotency: clients send `Idempotency-Key`; the API stores the key with the response hash for 10 minutes in a small table.

## Client-driven batching

Vercel functions cannot run background workers, so the browser drives bulk runs: it splits ready items into chunks of 8, calls POST /v1/generations sequentially with concurrency 1, and updates a progress bar from the responses. Item state lives in Postgres, so a closed tab resumes where it stopped. Document this as ADR-3 and say in the README that a worker is the upgrade path.

## Trace algorithm

1. Tokenize the output with the same number and identifier regexes used in scoring.
2. For each match, search the normalized source fields in order: part_number, model_number, title, specs_text, features, brand, color, material.
3. Emit `{start, end, text, kind: number|identifier, found: bool, source_field, source_span}`.
4. The UI underlines found matches solid green and missing ones wavy red, and highlights `source_span` on hover or focus.

## API surface (all under /v1)

```
POST   /imports                      create import from rows, returns items with readiness
POST   /imports/sample               create the sample catalog for the current user
GET    /imports, /imports/{id}       list and detail with status counts
GET    /items?import_id=&status=&verdict=&cursor=
PATCH  /items/{id}                   edit product fields, recompute readiness
POST   /generations                  1 to 8 products or item ids, mode, returns results
POST   /items/{id}/verify            verify edited text without the GPU
POST   /reviews                      approve, edit, reject, override_blocked
POST   /exports                      csv generic or shopify, returns file
GET    /exports/feedback.jsonl
GET    /insights                     counts, block reasons, edit ratio, time saved inputs
GET    /quota                        remaining live runs and reset time
POST   /keys, GET /keys, DELETE /keys/{id}
GET    /healthz, /readyz, /status
POST   /maintenance/purge            secret-protected, called by GitHub Actions
```

Errors use RFC 7807. Cursor pagination. Generated TypeScript types come from the OpenAPI document.

## Security and privacy

- Internal JWT: HS256, 60 seconds, audience `groundwork-api`. API keys: random 32 bytes, shown once, stored as SHA-256 with a visible prefix.
- Every query filters by user_id. Tests prove user B cannot read, edit or export user A data (the IDOR suite).
- Limits: JSON body 1 MB, 200 rows per import for signed-in users, field lengths, feature count 8, rate limits per scope from quota_ledger.
- CORS allowlist for the web origin only. Security headers from Next.
- Product text is untrusted: rendered as text only; the model has no tools.
- CSV formula injection neutralized on export.
- Secrets only in Vercel and Hugging Face secret stores. The Space token is a read-scope token.
- Logs store hashes and metadata, not full product text, at INFO level.
- Guest data purged after 7 days.

## Observability

- JSON logs with request_id and user scope, written to Vercel logs.
- Sentry on web and API for errors.
- `/status` returns rolling counts: requests, cache hit rate, quota used today, verdict mix, median latency. The public Status page renders it and doubles as a portfolio feature.
- GitHub Actions `keepalive.yml` every 12 hours.

## Testing strategy

| Layer | What | Where |
|---|---|---|
| Unit | verification rules, trace spans, readiness, export, CSV injection | apps/api/tests |
| Parity | rendered prompt equals render_chat_example for 20 fixtures | apps/api/tests/test_prompt_parity.py |
| Contract | API against mock LLM, error shapes, idempotency | apps/api/tests |
| Authorization | cross-user access denied on every route | apps/api/tests/test_idor.py |
| Component | review workspace, trace hover, keyboard map | Vitest + Testing Library |
| E2E | sample catalog to approve to export, with mock LLM | Playwright |
| Accessibility | axe checks on main screens | Playwright + axe |
| Model smoke | 10 products against local GGUF on a GitHub runner at release | .github/workflows/release.yml |
| Model full | 316 products on Kaggle, results committed | eval/results |

Live Space calls are never made in CI because they spend the daily quota.

## CI/CD

- `ci.yml`: ruff, pyright, pytest, web lint, typecheck, unit tests, build.
- `e2e.yml`: Playwright against docker compose with the mock LLM.
- `release.yml` on tag: CPU smoke eval with llama.cpp, then push the Space repo with the HF token secret. Vercel deploys from Git automatically.
- `keepalive.yml`, `purge.yml` scheduled.
- Branch protection on main, conventional commits, Dependabot.

## Local stack

`docker compose --profile cpu-llm up` starts Postgres, API, web and a llama.cpp server with the Q4_K_M GGUF. Without the profile, the API uses the mock LLM. A recruiter can run the whole product with one command.

## Architecture decision records to write (one short page each, in docs/adr)

1. FastAPI instead of Next-only, to reuse the training-time verification code.
2. Verification is deterministic code outside the model.
3. Client-driven batching because free hosting has no workers.
4. Neon instead of Supabase, because free Supabase projects pause after a week idle.
5. ZeroGPU Space with a quota ledger, plus local GGUF mode.
6. Serve a merged model, justified by the fidelity study.
7. Guest-first access with expiring data.
8. Sample catalog built from the held-out test split, labelled as precomputed.
