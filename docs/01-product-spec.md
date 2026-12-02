# 01 Product spec

## Principles

1. Show your work. Every number in generated copy links to the field it came from.
2. Block, do not hope. Anything unverifiable is held back from export until a human decides.
3. First value in under two minutes. A visitor needs no signup and no file.
4. Review is the main job. The review workspace is the product; generation is a step before it.
5. Be honest about limits: quota, cold starts, scope of the model.

## Features and priorities

P0 is the recruiter-ready core. P1 adds depth. P2 only if time allows.

### F1 Guest demo and sample catalog (P0)
- Landing page has one primary action: "Try the sample catalog". No signup. Creates a guest user (expires in 7 days) and an import of 25 products from the held-out test split with precomputed generations.
- Precomputed results are labelled "Precomputed from the held-out test set". Live generation is available per item when quota allows.
- Acceptance: new visitor reaches the review workspace with 25 items in two clicks; works with the inference Space asleep.

### F2 Import, mapping and readiness check (P0)
- Upload CSV or paste rows. Auto-detect columns for title, brand, product type, part number, model number, material, color, specs, features. User confirms mapping.
- Readiness score per row (0 to 100) with fix hints. Rows under 50 are excluded from the default run.
- Acceptance: a messy CSV with 200 rows maps in under a minute; hints name the missing field; rows can be edited inline.

### F3 Generation (P0)
- Single product playground and batch from an import. Batches of up to 8 products per inference call. Client-driven: the browser sends chunks, so no background workers are needed.
- Modes: precise (greedy, default) and varied (temperature 0.3, top_p 0.9). Cache by input hash, model version and mode.
- Quota meter always visible while generating. Out of quota: serve cache, offer sample catalog, explain when quota resets.
- Acceptance: 8 products generate in one call; repeat requests return from cache in under 300 ms; exhausted quota never produces a raw error.

### F4 Verification engine and trace (P0)
- Runs on every generation, in the API, using packages/ml scoring. See rules below.
- Returns a verdict, metrics and a trace: for each number or identifier in the output, whether it was found and in which source field.
- Acceptance: a seeded test with a hallucinated number is blocked; trace spans index the exact characters.

### F5 Review workspace (P0)
- Queue on the left, source fields and draft side by side, checks panel. Keyboard driven: J and K move, A approves, E edits, X rejects, R regenerates, G toggles source highlight.
- Blocked items cannot be approved as is. "Fix and re-verify" runs verification on the edited text. "Override" requires a reason and is logged.
- Acceptance: a reviewer can clear 25 items using only the keyboard; edits re-verify in under 500 ms.

### F6 Export (P0 generic, P1 platform templates)
- Generic CSV: sku, title, description, verdict, reviewer_action, source_row.
- Shopify product CSV mapping (P1): Handle, Title, Body (HTML) wrapped in a paragraph, Vendor, Type.
- WooCommerce mapping (P2).
- Default export contains only verified and approved items. A confirmation shows counts: "Export 42 verified. 5 in review and 2 blocked are left out."
- Cells starting with = + - @ are prefixed to prevent CSV formula injection.
- Acceptance: blocked items never appear in the default export; test covers formula injection.

### F7 Catalog health and ROI (P1)
- Dashboard: verified, review, blocked counts; most common block reasons; median edit ratio; time saved estimate with an editable calculator.

### F8 Model page (P0 for recruiters)
- Model card: base model, adapter, data pipeline funnel (94,327 to 3,155), training setup, loss curve.
- Eval explorer: all 316 test products with input, reference, base output, tuned output, metrics. Filter by verdict. Failure analysis page for the 8 products with ungrounded numbers.
- Serving fidelity table: adapter, merged, GGUF variants.
- Acceptance: loads from static JSON in eval/results with no GPU; every metric on the page is reproducible by a script in the repo.

### F9 Public API and keys (P1)
- POST /v1/generations with API key, OpenAPI docs at /docs, curl examples, per-key daily limit.

### F10 Feedback export (P1)
- Download approved pairs as JSONL for the next fine-tune: input, generated, approved, edit_ratio.

### F11 Compare (P1)
- Base vs fine-tuned side by side for the sample products, precomputed from your existing eval outputs.

### F12 Bring your own endpoint (P2)
- Settings field for an OpenAI-compatible URL (local llama.cpp or Ollama) for users who want unlimited local generation.

## Item states

imported -> needs_input or ready -> queued -> generated (verdict: verified, review or blocked) -> approved or rejected -> exported.
Regeneration or edit creates a new generation row and returns the item to generated.

## Verification rules

Verdict-driving:

| Id | Rule | Verdict if failed |
|---|---|---|
| V1 | Every number token (integers, decimals, fractions such as 11-3/4, with units) and every part or model code in the output appears in the input fields given to the model, after normalization of case, spacing and x separators | blocked |
| V2 | Content-word grounding is at least 0.85 | review |
| V3 | Length is 25 to 180 words | review |
| V4 | Single paragraph, no Markdown or HTML after cleaning | review |

Hints only (shown, do not change the verdict): brand missing from output; very high copy ratio; title echoed verbatim.

Retry: if the greedy output is blocked or review, try one varied-mode attempt when quota allows and keep the better result by (V1 pass, word grounding).

Thresholds are starting values. Tune V2 on the 316 test outputs and record the choice in an ADR.

## Readiness rules

| Check | Points | Hint |
|---|---|---|
| Title has at least 4 words | 20 | "Title is short. Add brand and part type." |
| At least 2 features | 25 | "Add one more feature bullet." |
| Brand present | 10 | "Add the brand." |
| Part or model number present | 15 | "Add the part number so it can be verified." |
| Looks like an appliance part (product_type or keyword match) | 15 | "This model was trained on appliance parts only." |
| Total input fits the token budget | 10 | "Shorten the feature text." |
| Specs present | 5 | "Specs improve accuracy." |

80 and above ready. 50 to 79 usable with warnings. Under 50 needs input.

## Limits (free tier realities)

- Guest: 25 rows per import, 3 imports, 10 live generations per day.
- Signed in: 200 rows per import, 1,000 items total, 40 live generations per day.
- A global daily GPU budget protects the shared quota. Cached results do not count.
- Guest data expires after 7 days. Signed-in data stays until deleted.
- Inputs over 700 tokens are truncated at the feature level with a visible warning.

## Out of scope

Auto-publishing to marketplaces, images, multi-language output, categories beyond appliances, payments, teams and roles, real-time collaboration.
