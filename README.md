# Product Description LLM — Grounded QLoRA Fine-Tuning of Qwen3-4B

Fine-tuning **`Qwen/Qwen3-4B-Instruct-2507`** with **4-bit QLoRA** (`TRL` + `PEFT` + `bitsandbytes`) to generate accurate, customer-ready e-commerce product descriptions strictly grounded in structured product attributes and key feature bullets — built on curated **`McAuley-Lab/Amazon-Reviews-2023`** (`Appliances`) metadata.

- **Fine-Tuned LoRA Adapter:** `EngFaizan/qwen3-4b-amazon-appliances-qlora`
- **Curated Dataset:** `EngFaizan/amazon-appliances-descriptions-clean` (`3,155` rows across `1,511` brands)
- **Base Model:** [`Qwen/Qwen3-4B-Instruct-2507`](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) (strictly non-thinking instruct variant)

---

## Key Results (Base vs. Fine-Tuned)

### 1. Head-to-Head Benchmark (`50` Held-Out Test Products)

| Model / Decoding | Mean Words | Word Grounding | Num Grounding | Perfect Num Grounding | 4-gram Copy Ratio | ROUGE-L |
|---|---:|---:|---:|---:|---:|---:|
| **Base `Qwen3-4B-Instruct-2507` (Greedy)** | `72.1` | `0.7302` | `0.9747` | `88.0%` | `0.0808` | `0.3063` |
| **Fine-Tuned QLoRA (Greedy)** | `49.9` | **`0.9817`** | **`1.0000`** | **`100.0%`** | `0.5428` | **`0.7715`** |
| **Fine-Tuned QLoRA (`Temp=0.3, top_p=0.9`)** | `50.0` | `0.9687` | **`1.0000`** | **`100.0%`** | `0.4965` | `0.7609` |

### 2. Full Test-Split Evaluation (`All 316` Unseen Products, Greedy)

| Metric | Score |
|---|---:|
| **Mean Word Grounding (`word_ground`)** | `0.9486` |
| **Mean Numerical Grounding (`num_ground`)** | `0.9951` |
| **Products with `100%` Grounded Numbers** | `97.5%` (`308 / 316`) |
| **Mean ROUGE-L F1** | `0.4651` |
| **Mean 4-gram Copy Ratio** | `0.6070` |
| **Mean Output Length** | `65.8` words |

### Example Qualitative Comparison (`B074R45NMV` & `B08NXQLXX1`)

- **Base model hallucination fixed:** On `B08NXQLXX1` (`11-3/4 x 12-7/8 x 3/32`), the base model misconverted fractions to decimals (`12.38"` instead of `12.875"`) and added Markdown formatting. The fine-tuned model preserved the exact dimensions (`11-3/4 x 12-7/8 x 3/32`) in clean single-paragraph catalog copy.
- **Catalog style alignment (`B074R45NMV`):**
  - **Generated (Greedy):** *"LASCO 37-2201 PCM Inline Ice Maker Filter Mounting Bracket for 2-Inch Diameter Filters, White. Ice maker water filter bracket. Fits 2-Inch ice maker filters. Use to securely mount ice maker filters. Ice maker filter snaps easily into bracket. Easy to install."*
  - **Reference:** *"LASCO 37-2201 Inline Water Filter, 2-Inch Mounting Bracket, Plastic, White. Ice maker water filter bracket. Fits 2-Inch ice maker filters. Use to securely mount ice maker filters. Ice maker filter snaps easily into bracket. Easy to install."*

---

## Data Curation Pipeline

Raw Amazon product metadata contains boilerplate legal disclaimers, duplicate manufacturer blocks (*"From the Manufacturer"*), reseller Mad-Libs templates, and specs in `details` that are not always passed to the model. A naive split leaks duplicates across train/val/test and trains the LLM to hallucinate ungrounded numbers.

Our modular curation pipeline (`src/product_description_llm/preprocessor.py`) transforms `94,327` raw records into `3,155` strictly grounded, leakage-free examples:

| Stage | Remaining Rows | Purpose |
|---|---:|---|
| Raw `raw_meta_Appliances` | `94,327` | Source parquet from `McAuley-Lab/Amazon-Reviews-2023` |
| Structural & template prefilter | `23,177` | `>=4` title words, `>=2` features, `25–180` desc words, drop reseller clones |
| Quality & noise rules | `17,000` | Real words (`>=15`), ASCII (`<=3%` non-ASCII), not number dump / title echo |
| Numerical grounding (`num_ground >= 0.85`) | `8,870` | Every number & part code in description must exist in saved inputs |
| Lexical grounding (`word_ground >= 0.36`) | `6,437` | Content words grounded strictly in model input fields |
| Anti-verbatim filter (`copy_ratio <= 0.65`) | `5,331` | Prevent pure copy-paste targets |
| Quality-ranked deduplication | `4,554` | Deduplicate normalized description, title, and `(brand, prefix)` |
| Brand capping (`max_per_brand = 45`) | **`3,155`** | Balanced across **`1,511`** canonicalized brands |

- **Splits (grouped on normalized description key):** `2,523` train / `316` validation / `316` test (`0` within-split duplicates and `0` cross-split description or title overlap).
- **Selected model inputs:** `title`, `brand`, `product_type`, `part_number`, `model_number`, `material`, `color`, `specs_text` (only descriptive specs: `dimensions`, `capacity`, `wattage`, `voltage`, `weight`, `quantity`, `installation_type`, `power_source`, `included_components`, `special_features`, `compatible_devices`), and `features`.

---

## Training Setup & Convergence

- **Hardware:** NVIDIA T4 GPU (16 GB VRAM, compute capability 7.5)
- **Quantization & LoRA:** 4-bit NF4 (`bnb_4bit_compute_dtype=torch.float16`), `r=16`, `lora_alpha=32`, `lora_dropout=0.05` on `q_proj`, `k_proj`, `v_proj`, `o_proj`, `gate_proj`, `up_proj`, `down_proj`
- **Loss & Formatting:** TRL `SFTTrainer` (`completion_only_loss=True`) using `Qwen/Qwen3-4B-Instruct-2507`'s native ChatML `chat_template` (`max_length=1024`, covering >99% of train/val sequences; p99 = `939` / `914` tokens)
- **Optimization:** `2` epochs (`316` steps, effective batch size `16`), `learning_rate=1.5e-4` (cosine schedule, `warmup_steps=16`), `paged_adamw_8bit`, `fp16=True` (with trainable LoRA weights restored to `float32` after `SFTTrainer.__init__` for T4 AMP `GradScaler` compatibility)

| Step | Train Loss | Val Loss | Entropy | Val Mean Token Acc |
|---:|---:|---:|---:|---:|
| 50 | `1.3794` | `1.4428` | `1.4192` | `69.73%` |
| 100 | `1.3400` | `1.3644` | `1.3253` | `71.31%` |
| 150 | `1.3425` | `1.3186` | `1.2840` | `72.06%` |
| 200 | `1.1257` | `1.3041` | `1.1936` | `72.44%` |
| 250 | `1.1937` | `1.2913` | `1.2000` | `72.85%` |
| 300 | `1.2335` | `1.2878` | `1.1951` | `72.88%` |
| **316** | **`1.1386`** | **`1.2877`** | **`1.1944`** | **`72.90%`** |

---

## Project Structure

```text
src/product_description_llm/
├── config.py          # Curation thresholds, model/dataset IDs, system prompt
├── cleaning.py        # Unicode/HTML normalization, boilerplate & template filtering
├── extractors.py      # Brand canonicalization, category & descriptive spec extraction
├── scoring.py         # Input-only grounding, material/claim checks & attribute coverage
├── compliance.py      # Marketplace policy, restricted-word & generic fluff linter
├── io.py              # Raw dataset loading & DatasetDict persistence
├── formatting.py      # Qwen3 ChatML formatting & tokenizer length audit
├── preprocessor.py    # End-to-end curation pipeline & CLI entrypoint
├── evaluator.py       # Batched inference, ROUGE-L, and grounding evaluation
└── notebooks/
    ├── curate_and_analyze.ipynb   # Run curation, audit leakage/plots, inspect tokens, push HF dataset
    ├── train_qwen3_qlora.ipynb    # Kaggle T4 x2 / Colab T4 QLoRA training notebook
    ├── evaluate_qwen3_qlora.ipynb # 316-row test eval + Base vs. Fine-Tuned comparison
    └── export_merged_gguf.ipynb   # Merge LoRA & quantize to Q4_K_M GGUF for CPU deployment

backend/
├── app.py             # FastAPI server (/api/generate, /api/audit, /api/batch/stream, SPA)
├── engine.py          # GGUF llama-cpp + mock engine with auto-repair guardrail loop
├── presets.py         # Curated sample SKUs from held-out test split
└── schemas.py         # Pydantic v2 schemas for single & batch compliance auditing

frontend/              # React + TypeScript + Tailwind 3-zone AI Studio UI
```

---

## Application Layer — Marketplace Compliance & Copy Gatekeeper

Built around the fine-tuned model to solve real seller pain points (spec hallucinations, Amazon restricted-word suppression, and bulk supplier CSV verification):

- **Post-Generation Auto-Repair Loop:** If `num_ground < 1.0`, a material/warranty claim contradicts inputs, or a policy blocker appears, the backend automatically executes a constrained zero-temperature repair pass before returning the copy.
- **Marketplace Policy Linter:** Flags absolute/safety claims (`"100% safe"`, `"chemical-free"`), promotional spam (`"best seller"`, `"free shipping"`), warranty claims, external URLs, and generic AI fluff.
- **Rufus / Attribute Fact Coverage:** Tracks whether `Brand`, `Part #`, `Model #`, `Material`, `Color`, and `Specs` are explicitly surfaced in the output.
- **3-Mode Studio UI:** **Single SKU Studio** (with interactive Provenance X-Ray, inline editing, and word-level Smart Diff), **Audit Existing Listing** (`/api/audit`), and **Batch CSV Audit** (`/api/batch/stream` with Verified-Safe CSV export).

---

## Quickstart

### 1. Run Data Curation Locally
```bash
uv sync
uv run python -m product_description_llm.preprocessor
```
Or open and run `src/product_description_llm/notebooks/curate_and_analyze.ipynb`.

### 2. Fine-Tune & Evaluate on GPU (Kaggle T4 x2 / Colab T4)
- **Train:** Run `src/product_description_llm/notebooks/train_qwen3_qlora.ipynb`
- **Evaluate:** Run `src/product_description_llm/notebooks/evaluate_qwen3_qlora.ipynb`

### 3. Inference with the Fine-Tuned Adapter

```python
import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

from product_description_llm.formatting import render_chat_example

base_id = "Qwen/Qwen3-4B-Instruct-2507"
adapter_id = "EngFaizan/qwen3-4b-amazon-appliances-qlora"

tokenizer = AutoTokenizer.from_pretrained(base_id)
base_model = AutoModelForCausalLM.from_pretrained(
    base_id,
    quantization_config=BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.float16,
    ),
    dtype=torch.float16,
    device_map="auto",
)
model = PeftModel.from_pretrained(base_model, adapter_id)
model.eval()

product = {
    "title": "GE WE11M23 Heating Element Assembly for Electric Dryers",
    "brand": "GE",
    "product_type": "Heating Elements",
    "part_number": "WE11M23",
    "model_number": "",
    "material": "",
    "color": "",
    "specs_text": "dimensions: 1.5 x 2.5 x 3.5 inches; weight: 1 pounds",
    "features": [
        "Replacement dryer heating element assembly generates the dryer's heat",
        "Includes the heating element and element housing",
    ],
    "description": "",
}

prompt = render_chat_example(product, tokenizer, add_generation_prompt=True)
inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
with torch.no_grad():
    out = model.generate(**inputs, max_new_tokens=200, do_sample=False)

print(tokenizer.decode(out[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))
```
