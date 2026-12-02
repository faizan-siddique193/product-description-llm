"""Merge QLoRA adapter into bf16 Qwen3 base weights and optionally push to Hugging Face Hub.

Designed to run in Google Colab or Kaggle (never merges on a 4-bit quantized model).
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

import torch
from peft import PeftModel
from product_description_llm.config import DEFAULT_MODEL_ID
from product_description_llm.evaluator import DEFAULT_ADAPTER_REPO
from product_description_llm.formatting import build_messages
from transformers import AutoModelForCausalLM, AutoTokenizer


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Merge Qwen3-4B QLoRA adapter in bfloat16 and push to Hugging Face Hub."
    )
    parser.add_argument("--base-model", default=DEFAULT_MODEL_ID)
    parser.add_argument("--adapter-repo", default=DEFAULT_ADAPTER_REPO)
    parser.add_argument("--output-dir", type=Path, default=Path("artifacts/merged-bf16"))
    parser.add_argument(
        "--push-repo-id",
        default="EngFaizan/qwen3-4b-amazon-appliances-qlora-merged",
        help="Target Hugging Face Hub model repository when --push is set.",
    )
    parser.add_argument(
        "--push",
        action="store_true",
        help="Push the merged bf16 weights and tokenizer to the Hugging Face Hub.",
    )
    parser.add_argument(
        "--smoke-test",
        action="store_true",
        help="Run a single prompt generation sanity check after merging.",
    )
    return parser.parse_args()


def merge_adapter(
    base_model_id: str,
    adapter_repo: str,
    output_dir: Path,
    push_repo_id: str = "",
    push: bool = False,
    smoke_test: bool = False,
) -> Path:
    """Load base model in bfloat16, merge LoRA weights, save locally, and optionally push."""
    output_dir.mkdir(parents=True, exist_ok=True)
    device_map: Any = "auto" if torch.cuda.is_available() else "cpu"

    print(f"Loading tokenizer from {base_model_id}...")
    tokenizer = AutoTokenizer.from_pretrained(base_model_id)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    print(f"Loading base model {base_model_id} in bfloat16...")
    base_model = AutoModelForCausalLM.from_pretrained(
        base_model_id,
        dtype=torch.bfloat16,
        device_map=device_map,
        low_cpu_mem_usage=True,
    )

    print(f"Attaching adapter {adapter_repo} and merging...")
    peft_model = PeftModel.from_pretrained(base_model, adapter_repo)
    merged_model = peft_model.merge_and_unload()  # type: ignore[operator]
    merged_model.eval()

    print(f"Saving merged bf16 model and tokenizer to {output_dir}...")
    merged_model.save_pretrained(output_dir, safe_serialization=True)
    tokenizer.save_pretrained(output_dir)

    manifest = {
        "base_model": base_model_id,
        "adapter_repo": adapter_repo,
        "dtype": "bfloat16",
        "output_dir": str(output_dir),
        "push_repo_id": push_repo_id if push else None,
    }
    (output_dir / "merge_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )

    if smoke_test:
        sample = {
            "title": "GE WE12M29 Dryer Drum Drive Belt",
            "brand": "GE",
            "part_number": "WE12M29",
            "features": ["OEM replacement belt for residential dryers"],
        }
        prompt = tokenizer.apply_chat_template(
            build_messages(sample), tokenize=False, add_generation_prompt=True
        )
        encoded = tokenizer(str(prompt), return_tensors="pt").to(merged_model.device)
        with torch.no_grad():
            out_ids = merged_model.generate(
                **encoded,
                max_new_tokens=96,
                do_sample=False,
                eos_token_id=tokenizer.eos_token_id,
                pad_token_id=tokenizer.pad_token_id,
            )
        prompt_len = int(encoded["input_ids"].shape[1])
        preview = tokenizer.decode(out_ids[0][prompt_len:], skip_special_tokens=True).strip()
        print(f"Smoke test generation:\n{preview}")

    if push:
        token = os.getenv("HF_TOKEN") or os.getenv("HUGGINGFACE_HUB_TOKEN")
        if not token:
            raise RuntimeError("HF_TOKEN must be set when pushing merged weights to the Hub")
        print(f"Pushing merged model to https://huggingface.co/{push_repo_id}...")
        merged_model.push_to_hub(push_repo_id, token=token, private=False)
        tokenizer.push_to_hub(push_repo_id, token=token, private=False)

    return output_dir


def main() -> None:
    args = parse_args()
    merge_adapter(
        base_model_id=args.base_model,
        adapter_repo=args.adapter_repo,
        output_dir=args.output_dir,
        push_repo_id=args.push_repo_id,
        push=args.push,
        smoke_test=args.smoke_test,
    )


if __name__ == "__main__":
    main()
