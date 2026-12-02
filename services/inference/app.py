"""Gradio ZeroGPU inference service for Groundwork appliance product copy."""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, cast

import torch
from product_description_llm.formatting import build_messages

try:
    import gradio as gr
except ImportError:  # Allow headless unit tests when gradio is not installed in CI.
    gr = None

if TYPE_CHECKING:
    from transformers import PreTrainedTokenizerBase

LOCAL_CPU_MODE = os.getenv("LOCAL_CPU_MODE", "0") == "1"
MODEL_ID = os.getenv("MODEL_ID", "EngFaizan/qwen3-4b-amazon-appliances-qlora-merged")
ADAPTER_ID = os.getenv("ADAPTER_ID", "")
MAX_INPUT_LENGTH = 1024
MAX_BATCH_SIZE = int(os.getenv("MAX_BATCH_SIZE", "16"))
DEFAULT_TOP_P = 0.9

_TOKENIZER: PreTrainedTokenizerBase | None = None
_MODEL: Any = None


def _get_gpu_decorator() -> Callable[[Callable[..., str]], Callable[..., str]]:
    """Return @spaces.GPU(duration=60) in ZeroGPU mode, or a no-op decorator in CPU mode."""
    if LOCAL_CPU_MODE:
        return lambda fn: fn

    import spaces

    return cast(Callable[[Callable[..., str]], Callable[..., str]], spaces.GPU(duration=60))


_gpu_decorator = _get_gpu_decorator()


def _load_model_and_tokenizer() -> tuple[Any, Any]:
    """Load the merged model (or base + adapter) lazily when inference is invoked."""
    global _MODEL, _TOKENIZER
    if _MODEL is not None and _TOKENIZER is not None:
        return _MODEL, _TOKENIZER

    from transformers import AutoModelForCausalLM, AutoTokenizer

    dtype = torch.float32 if LOCAL_CPU_MODE else torch.bfloat16
    tokenizer = AutoTokenizer.from_pretrained(MODEL_ID)
    tokenizer.padding_side = "left"
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    model_kwargs: dict[str, Any] = {"dtype": dtype, "low_cpu_mem_usage": True}

    model = AutoModelForCausalLM.from_pretrained(MODEL_ID, **model_kwargs)
    if ADAPTER_ID:
        from peft import PeftModel

        model = PeftModel.from_pretrained(model, ADAPTER_ID)
    model = cast(Any, model).to("cpu")
    model.eval()

    _MODEL = model
    _TOKENIZER = tokenizer
    return _MODEL, _TOKENIZER


def build_prompt_texts(items: list[dict[str, Any]], tokenizer: Any) -> list[str]:
    """Build chat-formatted prompt strings strictly through packages/ml build_messages."""
    prompts: list[str] = []
    for item in items:
        messages = build_messages(item)
        rendered = tokenizer.apply_chat_template(
            messages,
            tokenize=False,
            add_generation_prompt=True,
        )
        prompts.append(str(rendered))
    return prompts


def parse_batch_payload(items_json: str) -> list[dict[str, Any]]:
    """Validate and parse the incoming JSON product list."""
    parsed = json.loads(items_json)
    if not isinstance(parsed, list):
        raise ValueError("items_json must decode to a JSON array of product objects")
    if len(parsed) > MAX_BATCH_SIZE:
        raise ValueError(f"Batch size {len(parsed)} exceeds limit of {MAX_BATCH_SIZE}")
    for entry in parsed:
        if not isinstance(entry, dict):
            raise ValueError("Each batch entry must be a JSON object")
    return cast(list[dict[str, Any]], parsed)


@_gpu_decorator
def generate_batch(
    items_json: str,
    max_new_tokens: int = 256,
    temperature: float = 0.0,
) -> str:
    """Generate appliance descriptions for a JSON list of product dicts."""
    items = parse_batch_payload(items_json)
    if not items:
        return "[]"

    model, tokenizer = _load_model_and_tokenizer()
    orig_padding_side = tokenizer.padding_side
    tokenizer.padding_side = "left"
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token_id = tokenizer.eos_token_id

    clamped_tokens = max(1, min(int(max_new_tokens), 512))
    temp = float(temperature)
    do_sample = temp > 0.0

    gen_kwargs: dict[str, Any] = {
        "max_new_tokens": clamped_tokens,
        "do_sample": do_sample,
        "eos_token_id": tokenizer.eos_token_id,
        "pad_token_id": tokenizer.pad_token_id,
    }
    if do_sample:
        gen_kwargs["temperature"] = temp
        gen_kwargs["top_p"] = DEFAULT_TOP_P

    try:
        prompts = build_prompt_texts(items, tokenizer)
        target_device = torch.device("cpu") if LOCAL_CPU_MODE else torch.device("cuda")
        if getattr(model, "device", torch.device("cpu")) != target_device:
            model = cast(Any, model).to(target_device)
        encoded = tokenizer(
            prompts,
            return_tensors="pt",
            padding=True,
            truncation=True,
            max_length=MAX_INPUT_LENGTH,
        )
        inputs = cast(Any, encoded).to(target_device)
        prompt_len = int(inputs["input_ids"].shape[1])

        with torch.no_grad():
            generated_ids = model.generate(**inputs, **gen_kwargs)

        texts = [
            str(
                tokenizer.decode(
                    cast(list[int], seq[prompt_len:].tolist()),
                    skip_special_tokens=True,
                )
            ).strip()
            for seq in generated_ids
        ]
        return json.dumps(texts)
    finally:
        tokenizer.padding_side = orig_padding_side


def build_demo() -> Any:
    """Construct the Gradio Blocks UI and register the generate_batch API endpoint."""
    if gr is None:
        raise RuntimeError("gradio must be installed to build the inference UI")

    with gr.Blocks(title="Groundwork Inference Service") as blocks:
        gr.Markdown("# Groundwork Appliance Copy Generator\nInternal ZeroGPU inference endpoint.")
        items_input = gr.Code(label="items_json", language="json", value="[]")
        with gr.Row():
            max_tokens_input = gr.Slider(
                minimum=32, maximum=512, value=256, step=16, label="max_new_tokens"
            )
            temp_input = gr.Slider(
                minimum=0.0, maximum=1.0, value=0.0, step=0.05, label="temperature"
            )
        run_button = gr.Button("Generate batch", variant="primary")
        output_json = gr.Code(label="outputs_json", language="json")

        run_button.click(
            fn=generate_batch,
            inputs=[items_input, max_tokens_input, temp_input],
            outputs=output_json,
            api_name="generate_batch",
        )
    return blocks


demo = build_demo() if gr is not None else None


if __name__ == "__main__":
    if demo is None:
        raise RuntimeError("gradio must be installed to launch services/inference/app.py")
    if not LOCAL_CPU_MODE:
        _load_model_and_tokenizer()
    demo.queue(max_size=16).launch()
