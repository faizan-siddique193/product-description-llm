"""Golden prompt-parity tests using 20 offline product fixtures and the Qwen3 template."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from product_description_llm.formatting import build_messages, render_chat_example
from tokenizers import Tokenizer
from tokenizers.models import BPE
from transformers import PreTrainedTokenizerFast

FIXTURES_DIR = Path(__file__).resolve().parent / "fixtures"
PRODUCTS_FIXTURE_PATH = FIXTURES_DIR / "prompt_parity_20.json"
CHAT_TEMPLATE_PATH = FIXTURES_DIR / "qwen3_chat_template.jinja"


def load_offline_qwen_tokenizer() -> PreTrainedTokenizerFast:
    """Build a minimal offline fast tokenizer loaded with Qwen3's exact chat_template."""
    chat_template = CHAT_TEMPLATE_PATH.read_text(encoding="utf-8")
    backend = Tokenizer(
        BPE(
            vocab={
                "<|endoftext|>": 0,
                "<|im_start|>": 1,
                "<|im_end|>": 2,
                "a": 3,
            },
            merges=[],
        )
    )
    return PreTrainedTokenizerFast(
        tokenizer_object=backend,
        eos_token="<|im_end|>",
        pad_token="<|endoftext|>",
        chat_template=chat_template,
    )


def load_parity_fixtures() -> list[dict[str, Any]]:
    """Load the 20 offline curated appliance test fixtures."""
    data: list[dict[str, Any]] = json.loads(PRODUCTS_FIXTURE_PATH.read_text(encoding="utf-8"))
    return data


def test_fixture_count_is_twenty() -> None:
    fixtures = load_parity_fixtures()
    assert len(fixtures) == 20


def test_prompt_parity_generation_prompt() -> None:
    """Verify build_messages + apply_chat_template matches render_chat_example across 20 items."""
    tokenizer = load_offline_qwen_tokenizer()
    fixtures = load_parity_fixtures()

    for product in fixtures:
        messages = build_messages(product)
        expected = str(
            tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=True,
            )
        )
        actual = render_chat_example(product, tokenizer, add_generation_prompt=True)
        assert actual == expected
        assert "<|im_start|>system\n" in actual
        assert "<|im_start|>user\n" in actual
        assert actual.endswith("<|im_start|>assistant\n")


def test_prompt_parity_training_chat_example() -> None:
    """Verify training formatting (with assistant response) also uses build_messages."""
    tokenizer = load_offline_qwen_tokenizer()
    fixtures = load_parity_fixtures()

    for product in fixtures:
        messages = build_messages(product) + [
            {"role": "assistant", "content": str(product.get("description", ""))}
        ]
        expected = str(
            tokenizer.apply_chat_template(
                messages,
                tokenize=False,
                add_generation_prompt=False,
            )
        )
        actual = render_chat_example(product, tokenizer, add_generation_prompt=False)
        assert actual == expected


def test_build_messages_handles_minimal_product_input() -> None:
    """Verify API-style minimal product dicts without optional specs or features do not raise."""
    tokenizer = load_offline_qwen_tokenizer()
    minimal = {"title": "Whirlpool Dryer Thermal Fuse", "features": ["OEM replacement fuse"]}
    rendered = render_chat_example(minimal, tokenizer, add_generation_prompt=True)
    assert "Title: Whirlpool Dryer Thermal Fuse" in rendered
    assert "- OEM replacement fuse" in rendered
