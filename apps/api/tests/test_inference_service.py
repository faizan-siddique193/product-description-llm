"""Offline unit tests for services/inference/app.py in CPU-only local test mode."""

from __future__ import annotations

import importlib
import json
import sys
from pathlib import Path
from typing import Any

import pytest
import torch
from product_description_llm.formatting import build_messages

from tests.test_prompt_parity import load_offline_qwen_tokenizer

INFERENCE_DIR = Path(__file__).resolve().parents[3] / "services" / "inference"


class _FakeEncoded(dict[str, Any]):
    """Minimal BatchEncoding stub supporting .to(device) on tensors."""

    def to(self, device: Any) -> _FakeEncoded:
        del device
        return self


class _FakeTokenizer:
    """Offline tokenizer wrapper adding mock encode/decode around Qwen3 template."""

    def __init__(self) -> None:
        self._base = load_offline_qwen_tokenizer()
        self.padding_side = "right"
        self.eos_token = "<|im_end|>"
        self.pad_token = "<|endoftext|>"
        self.eos_token_id = 2
        self.pad_token_id = 0
        self.last_call_kwargs: dict[str, Any] = {}

    def apply_chat_template(
        self,
        messages: list[dict[str, str]],
        tokenize: bool = False,
        add_generation_prompt: bool = True,
    ) -> str:
        return str(
            self._base.apply_chat_template(
                messages,
                tokenize=tokenize,
                add_generation_prompt=add_generation_prompt,
            )
        )

    def __call__(
        self,
        prompts: list[str],
        return_tensors: str = "pt",
        padding: bool = True,
        truncation: bool = True,
        max_length: int = 1024,
    ) -> _FakeEncoded:
        self.last_call_kwargs = {
            "prompts": prompts,
            "return_tensors": return_tensors,
            "padding": padding,
            "truncation": truncation,
            "max_length": max_length,
            "padding_side_during_call": self.padding_side,
        }
        batch_size = len(prompts)
        input_ids = torch.full((batch_size, 4), 3, dtype=torch.long)
        return _FakeEncoded({"input_ids": input_ids})

    def decode(self, token_ids: list[int], skip_special_tokens: bool = True) -> str:
        del skip_special_tokens
        return f"decoded-{len(token_ids)}"


class _FakeModel:
    """Stub causal LM recording generation kwargs and appending two new token IDs."""

    def __init__(self) -> None:
        self.device = torch.device("cpu")
        self.last_generate_kwargs: dict[str, Any] = {}

    def generate(self, **kwargs: Any) -> torch.Tensor:
        self.last_generate_kwargs = kwargs
        input_ids: torch.Tensor = kwargs["input_ids"]
        extra = torch.tensor([[7, 8]] * input_ids.shape[0], dtype=torch.long)
        return torch.cat([input_ids, extra], dim=1)


def _import_inference_app(monkeypatch: pytest.MonkeyPatch) -> Any:
    monkeypatch.setenv("LOCAL_CPU_MODE", "1")
    if str(INFERENCE_DIR) not in sys.path:
        sys.path.insert(0, str(INFERENCE_DIR))
    sys.modules.pop("app", None)
    sys.modules.pop("spaces", None)
    return importlib.import_module("app")


def test_local_cpu_mode_does_not_import_spaces(monkeypatch: pytest.MonkeyPatch) -> None:
    app_module = _import_inference_app(monkeypatch)
    assert app_module.LOCAL_CPU_MODE is True
    assert "spaces" not in sys.modules


def test_build_prompt_texts_matches_build_messages(monkeypatch: pytest.MonkeyPatch) -> None:
    app_module = _import_inference_app(monkeypatch)
    tok = _FakeTokenizer()
    items = [{"title": "GE Dryer Belt WE12M29", "brand": "GE", "features": ["Genuine belt"]}]
    prompts = app_module.build_prompt_texts(items, tok)
    expected = tok.apply_chat_template(
        build_messages(items[0]),
        tokenize=False,
        add_generation_prompt=True,
    )
    assert prompts == [expected]


def test_parse_batch_payload_validation(monkeypatch: pytest.MonkeyPatch) -> None:
    app_module = _import_inference_app(monkeypatch)
    with pytest.raises(ValueError, match="JSON array"):
        app_module.parse_batch_payload("{}")
    too_many = json.dumps([{"title": f"Item {i}"} for i in range(app_module.MAX_BATCH_SIZE + 1)])
    with pytest.raises(ValueError, match="exceeds limit"):
        app_module.parse_batch_payload(too_many)


def test_generate_batch_offline_cpu_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    app_module = _import_inference_app(monkeypatch)
    fake_model = _FakeModel()
    fake_tok = _FakeTokenizer()
    monkeypatch.setattr(app_module, "_load_model_and_tokenizer", lambda: (fake_model, fake_tok))

    assert app_module.generate_batch("[]") == "[]"

    payload = json.dumps([{"title": "Whirlpool Filter", "features": ["NSF certified"]}])
    out_json = app_module.generate_batch(payload, max_new_tokens=256, temperature=0.0)
    assert json.loads(out_json) == ["decoded-2"]
    assert fake_tok.last_call_kwargs["padding_side_during_call"] == "left"
    assert fake_tok.last_call_kwargs["truncation"] is True
    assert fake_tok.last_call_kwargs["max_length"] == 1024
    assert fake_tok.padding_side == "right"
    assert fake_model.last_generate_kwargs["do_sample"] is False

    app_module.generate_batch(payload, max_new_tokens=999, temperature=0.3)
    assert fake_model.last_generate_kwargs["do_sample"] is True
    assert fake_model.last_generate_kwargs["temperature"] == 0.3
    assert fake_model.last_generate_kwargs["top_p"] == 0.9
    assert fake_model.last_generate_kwargs["max_new_tokens"] == 512
