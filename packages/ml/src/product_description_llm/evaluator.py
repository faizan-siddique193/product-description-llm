"""Evaluation helpers for base vs. fine-tuned product description generation."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any, cast

import pandas as pd
import torch

from product_description_llm.config import DEFAULT_MODEL_ID
from product_description_llm.formatting import render_chat_example
from product_description_llm.scoring import compute_grounding_metrics

if TYPE_CHECKING:
    from peft import PeftModel
    from transformers import PreTrainedTokenizerBase

DEFAULT_ADAPTER_REPO = "EngFaizan/qwen3-4b-amazon-appliances-qlora"


def _tokenize_words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def rouge_l_f1(prediction: str, reference: str) -> float:
    """Compute token-level ROUGE-L F1 without requiring external packages."""
    pred_toks = _tokenize_words(prediction)
    ref_toks = _tokenize_words(reference)
    if not pred_toks or not ref_toks:
        return 0.0

    # Standard 1D-space DP for LCS length
    dp = [0] * (len(ref_toks) + 1)
    for p_tok in pred_toks:
        prev = 0
        for j, r_tok in enumerate(ref_toks, start=1):
            temp = dp[j]
            dp[j] = prev + 1 if p_tok == r_tok else max(dp[j], dp[j - 1])
            prev = temp
    lcs = dp[-1]
    if lcs == 0:
        return 0.0

    prec = lcs / len(pred_toks)
    rec = lcs / len(ref_toks)
    return 2.0 * prec * rec / (prec + rec)


def score_generated_description(row: dict[str, Any], generated: str) -> dict[str, Any]:
    """Compute grounding, copy ratio, length, and ROUGE-L for one prediction."""
    scored_row = pd.Series(
        {
            **row,
            "description": generated,
            "specs": {"specs": row.get("specs_text", "")},
        }
    )
    metrics = cast(dict[str, Any], compute_grounding_metrics(scored_row).to_dict())
    return {
        "parent_asin": row["parent_asin"],
        "brand": row.get("brand", ""),
        "product_type": row.get("product_type", ""),
        "n_words": int(metrics["n_words"]),
        "word_ground": float(metrics["word_ground"]),
        "num_ground": float(metrics["num_ground"]),
        "copy_ratio": float(metrics["copy_ratio"]),
        "rouge_l": rouge_l_f1(generated, row["description"]),
        "generated": generated,
        "reference": row["description"],
    }


def load_finetuned_model(
    base_model_id: str = DEFAULT_MODEL_ID,
    adapter_id_or_path: str = DEFAULT_ADAPTER_REPO,
) -> PeftModel:
    """Load 4-bit base Qwen3 model in float16 and attach the fine-tuned LoRA adapter."""
    from peft import PeftModel
    from transformers import AutoModelForCausalLM, BitsAndBytesConfig

    bnb_config = BitsAndBytesConfig(
        load_in_4bit=True,
        bnb_4bit_quant_type="nf4",
        bnb_4bit_use_double_quant=True,
        bnb_4bit_compute_dtype=torch.float16,
    )
    base_model = AutoModelForCausalLM.from_pretrained(
        base_model_id,
        quantization_config=bnb_config,
        dtype=torch.float16,
        attn_implementation="sdpa",
        device_map={"": 0},
    )
    model = PeftModel.from_pretrained(base_model, adapter_id_or_path)
    model.eval()
    return model


def generate_batch_predictions(
    model: Any,
    tokenizer: PreTrainedTokenizerBase,
    rows: list[dict[str, Any]],
    batch_size: int = 8,
    max_new_tokens: int = 220,
    do_sample: bool = False,
    temperature: float = 0.3,
    top_p: float = 0.9,
) -> list[str]:
    """Generate descriptions in batches with left-padding for fast T4 evaluation."""
    orig_padding_side = tokenizer.padding_side
    tokenizer.padding_side = "left"
    outputs: list[str] = []

    gen_kwargs: dict[str, Any] = {
        "max_new_tokens": max_new_tokens,
        "do_sample": do_sample,
        "eos_token_id": tokenizer.eos_token_id,
        "pad_token_id": tokenizer.pad_token_id,
    }
    if do_sample:
        gen_kwargs["temperature"] = temperature
        gen_kwargs["top_p"] = top_p

    try:
        from tqdm.auto import tqdm

        for start in tqdm(range(0, len(rows), batch_size), desc="Generating"):
            batch_rows = rows[start : start + batch_size]
            prompts = [
                render_chat_example(r, tokenizer, add_generation_prompt=True)
                for r in batch_rows
            ]
            inputs = cast(Any, tokenizer(prompts, return_tensors="pt", padding=True)).to(
                model.device
            )
            prompt_len = int(inputs["input_ids"].shape[1])
            with torch.no_grad():
                gen_ids = model.generate(**inputs, **gen_kwargs)
            for seq in gen_ids:
                token_ids = cast(list[int], seq[prompt_len:].tolist())
                text = str(tokenizer.decode(token_ids, skip_special_tokens=True)).strip()
                outputs.append(text)
    finally:
        tokenizer.padding_side = orig_padding_side

    return outputs


def evaluate_split(
    model: Any,
    tokenizer: PreTrainedTokenizerBase,
    dataset_split: Any,
    max_samples: int | None = None,
    batch_size: int = 8,
    do_sample: bool = False,
    temperature: float = 0.3,
    top_p: float = 0.9,
) -> pd.DataFrame:
    """Run batched generation and return per-row evaluation metrics."""
    rows = [dict(r) for r in dataset_split]
    if max_samples is not None:
        rows = rows[:max_samples]

    preds = generate_batch_predictions(
        model=model,
        tokenizer=tokenizer,
        rows=rows,
        batch_size=batch_size,
        do_sample=do_sample,
        temperature=temperature,
        top_p=top_p,
    )
    records = [score_generated_description(row, pred) for row, pred in zip(rows, preds)]
    return pd.DataFrame(records)


def summarize_metrics(df: pd.DataFrame, label: str) -> dict[str, Any]:
    """Compute aggregate summary statistics for an evaluation DataFrame."""
    df_any = cast(Any, df)
    return {
        "run": label,
        "samples": int(len(df)),
        "mean_words": round(float(df_any["n_words"].mean()), 1),
        "mean_word_ground": round(float(df_any["word_ground"].mean()), 4),
        "mean_num_ground": round(float(df_any["num_ground"].mean()), 4),
        "pct_perfect_num_ground": round(float((df_any["num_ground"] == 1.0).mean() * 100), 1),
        "mean_copy_ratio": round(float(df_any["copy_ratio"].mean()), 4),
        "mean_rouge_l": round(float(df_any["rouge_l"].mean()), 4),
    }
