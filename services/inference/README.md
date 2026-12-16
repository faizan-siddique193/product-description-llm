# Groundwork Inference Service

Gradio ZeroGPU inference service for Groundwork appliance product copy. Exposes the `generate_batch` API endpoint (`api_name="generate_batch"`) consumed by `apps/api` and builds all prompts through `product_description_llm.formatting.build_messages`.

## Environment variables

- `MODEL_ID`: Hugging Face model repo or local directory. Defaults to `EngFaizan/qwen3-4b-amazon-appliances-qlora-merged`.
- `ADAPTER_ID`: Optional LoRA adapter repo if `MODEL_ID` points to the unmerged base model. Leave empty when serving the merged bf16 model.
- `LOCAL_CPU_MODE`: Set to `1` for CPU-only local testing. Disables `@spaces.GPU`, loads in `float32` on CPU, and never imports `spaces`.
- `MAX_BATCH_SIZE`: Maximum items accepted per `generate_batch` call. Defaults to `16`.

## CPU-only local test mode

Run locally without `spaces` or a CUDA GPU:

```bash
uv pip install -r services/inference/requirements.txt
uv pip install -e packages/ml --no-deps
LOCAL_CPU_MODE=1 MODEL_ID=Qwen/Qwen3-4B-Instruct-2507 uv run python services/inference/app.py
```

Note: CPU inference on a 4B model uses ~8 to 16 GB RAM and is intended for smoke tests.

## Deploy to Hugging Face Spaces (ZeroGPU, free tier)

1. Push the merged bf16 model with `eval/merge_and_push.py` from Colab or Kaggle.
2. Create a Hugging Face Space with:
   - SDK: `Gradio`
   - Hardware: `ZeroGPU` (free tier)
3. Pin the exact commit SHA for `packages/ml` in `services/inference/requirements.txt` before pushing.
4. Set Space repository variable `MODEL_ID` to your merged model repo (for example `EngFaizan/qwen3-4b-amazon-appliances-qlora-merged`).
5. Copy `services/inference/app.py` and `services/inference/requirements.txt` to the Space root (`README.md` on the Space needs standard Hugging Face YAML frontmatter with `sdk: gradio`).
6. Verify the `generate_batch` API route is callable from `gradio_client` against `[{}]` payloads.
