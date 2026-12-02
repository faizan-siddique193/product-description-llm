"""Qwen3 chat-template formatting and tokenizer length verification."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, cast

from product_description_llm.config import DEFAULT_MODEL_ID, SYSTEM_PROMPT

if TYPE_CHECKING:
    from datasets import DatasetDict
    from transformers import PreTrainedTokenizerBase

PROMPT_ATTRIBUTE_FIELDS: list[tuple[str, str]] = [
    ("Brand", "brand"),
    ("Category", "product_type"),
    ("Part Number", "part_number"),
    ("Model", "model_number"),
    ("Material", "material"),
    ("Color/Finish", "color"),
    ("Specifications", "specs_text"),
]


def format_user_prompt(row: dict[str, Any]) -> str:
    """Build a deterministic user prompt from non-empty product attributes and features."""
    lines: list[str] = [f"Title: {row.get('title', '')}"]
    for label, key in PROMPT_ATTRIBUTE_FIELDS:
        if row.get(key):
            lines.append(f"{label}: {row[key]}")

    lines.append("Key Features:")
    for feat in row.get("features") or []:
        lines.append(f"- {feat}")

    lines.append(
        "\nWrite a concise, accurate, customer-ready product description "
        "grounded strictly in the provided attributes and features."
    )
    return "\n".join(lines)


def build_messages(
    product: dict[str, Any],
    system_prompt: str = SYSTEM_PROMPT,
) -> list[dict[str, str]]:
    """Return the system and user chat messages for prompt parity across API and inference."""
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": format_user_prompt(product)},
    ]


def to_prompt_completion(
    row: dict[str, Any],
    system_prompt: str = SYSTEM_PROMPT,
) -> dict[str, list[dict[str, str]]]:
    """Format a curated record into TRL conversational prompt/completion format."""
    return {
        "prompt": build_messages(row, system_prompt=system_prompt),
        "completion": [
            {"role": "assistant", "content": row["description"]},
        ],
    }


def load_qwen_tokenizer(model_id: str = DEFAULT_MODEL_ID) -> PreTrainedTokenizerBase:
    """Load the Qwen3 tokenizer with clean padding defaults for SFT."""
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_id)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token
    return tokenizer


def render_chat_example(
    row: dict[str, Any],
    tokenizer: PreTrainedTokenizerBase,
    add_generation_prompt: bool = False,
    system_prompt: str = SYSTEM_PROMPT,
) -> str:
    """Render a curated record using the model's native Jinja2 chat_template."""
    messages = build_messages(row, system_prompt=system_prompt)
    if not add_generation_prompt:
        messages = messages + [{"role": "assistant", "content": str(row.get("description", ""))}]
    rendered = tokenizer.apply_chat_template(
        messages,
        tokenize=False,
        add_generation_prompt=add_generation_prompt,
    )
    return str(rendered)


def prepare_sft_splits(
    dataset_dict: DatasetDict,
    system_prompt: str = SYSTEM_PROMPT,
) -> DatasetDict:
    """Convert curated DatasetDict splits into TRL prompt/completion format."""
    return dataset_dict.map(
        lambda row: to_prompt_completion(row, system_prompt=system_prompt),
        remove_columns=dataset_dict["train"].column_names,
    )


def compute_token_length_stats(
    dataset_dict: DatasetDict,
    tokenizer: PreTrainedTokenizerBase,
    system_prompt: str = SYSTEM_PROMPT,
) -> dict[str, dict[str, int]]:
    """Measure exact rendered token lengths across splits using the model tokenizer."""
    import numpy as np

    stats: dict[str, dict[str, int]] = {}
    for split_name, ds in dataset_dict.items():
        rendered = [
            render_chat_example(
                row, tokenizer, add_generation_prompt=False, system_prompt=system_prompt
            )
            for row in ds
        ]
        encoded = cast(list[list[int]], tokenizer(rendered, add_special_tokens=False)["input_ids"])
        lengths = np.array([len(ids) for ids in encoded])
        stats[split_name] = {
            "rows": int(len(lengths)),
            "min": int(lengths.min()),
            "p50": int(np.percentile(lengths, 50)),
            "p95": int(np.percentile(lengths, 95)),
            "p99": int(np.percentile(lengths, 99)),
            "max": int(lengths.max()),
        }
    return stats
