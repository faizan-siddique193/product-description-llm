"""Inference engine abstraction supporting GGUF (llama-cpp) and deterministic mock mode."""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Iterator
from typing import Any

import pandas as pd
from huggingface_hub import hf_hub_download

from backend.schemas import GenerateRequest, GroundingMetrics
from product_description_llm.config import SYSTEM_PROMPT
from product_description_llm.formatting import format_user_prompt
from product_description_llm.scoring import compute_grounding_metrics

DEFAULT_GGUF_REPO = os.environ.get("GGUF_REPO_ID", "EngFaizan/qwen3-4b-amazon-appliances-gguf")
DEFAULT_GGUF_FILE = os.environ.get("GGUF_FILENAME", "qwen3-4b-appliances-q4_k_m.gguf")


def build_row_dict(req: GenerateRequest) -> dict[str, Any]:
    """Convert API request into the schema expected by formatting & grounding helpers."""
    return {
        "title": req.title.strip(),
        "brand": req.brand.strip(),
        "product_type": req.product_type.strip(),
        "part_number": req.part_number.strip(),
        "model_number": req.model_number.strip(),
        "material": req.material.strip(),
        "color": req.color.strip(),
        "specs_text": req.specs_text.strip(),
        "features": [f.strip() for f in req.features if f.strip()],
    }


def score_output(req: GenerateRequest, description: str, latency_ms: float) -> GroundingMetrics:
    """Compute real-time grounding and copy metrics for the generated description."""
    row = build_row_dict(req)
    scored = compute_grounding_metrics(
        pd.Series(
            {
                **row,
                "description": description,
                "specs": {"specs": row["specs_text"]},
            }
        )
    )
    num_ground = float(scored["num_ground"])
    word_ground = float(scored["word_ground"])
    return GroundingMetrics(
        n_words=int(scored["n_words"]),
        word_ground=round(word_ground, 4),
        num_ground=round(num_ground, 4),
        copy_ratio=round(float(scored["copy_ratio"]), 4),
        grounding_passed=(num_ground >= 0.85 and word_ground >= 0.36),
        latency_ms=round(latency_ms, 1),
    )


class DescriptionEngine:
    """Thread-safe wrapper around llama-cpp-python GGUF or a lightweight mock backend."""

    def __init__(self) -> None:
        self.backend_mode = os.environ.get("LLM_BACKEND", "gguf").lower()
        self.model_repo = DEFAULT_GGUF_REPO
        self._llm: Any = None
        self._lock = threading.Lock()

    @property
    def is_loaded(self) -> bool:
        return self.backend_mode == "mock" or self._llm is not None

    def ensure_loaded(self) -> None:
        """Lazily download and initialize the GGUF model on CPU."""
        if self.backend_mode == "mock" or self._llm is not None:
            return
        with self._lock:
            if self._llm is not None:
                return
            from llama_cpp import Llama

            local_path = os.environ.get("GGUF_LOCAL_PATH")
            if local_path and os.path.exists(local_path):
                model_path = local_path
            else:
                model_path = hf_hub_download(
                    repo_id=self.model_repo,
                    filename=DEFAULT_GGUF_FILE,
                    token=os.environ.get("HF_TOKEN") or None,
                )

            n_threads = int(os.environ.get("LLAMA_N_THREADS", "2"))
            n_ctx = int(os.environ.get("LLAMA_N_CTX", "1536"))
            self._llm = Llama(
                model_path=model_path,
                n_ctx=n_ctx,
                n_threads=n_threads,
                verbose=False,
            )

    def _mock_generate(self, req: GenerateRequest) -> str:
        """Deterministic grounded synthesis used in CI and local UI dev without GGUF."""
        row = build_row_dict(req)
        parts = [f"{row['title']}."]
        for feat in row["features"][:4]:
            sentence = feat.rstrip(".")
            parts.append(f"{sentence}.")
        if row["material"] or row["color"]:
            attrs = " ".join(x for x in [row["color"], row["material"]] if x)
            parts.append(f"Finished in {attrs}.")
        return " ".join(parts)

    def generate(self, req: GenerateRequest) -> tuple[str, str, GroundingMetrics]:
        """Generate a complete product description and return (text, prompt, metrics)."""
        row = build_row_dict(req)
        user_prompt = format_user_prompt(row)
        t0 = time.perf_counter()

        if self.backend_mode == "mock":
            text = self._mock_generate(req)
        else:
            self.ensure_loaded()
            with self._lock:
                resp = self._llm.create_chat_completion(
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                    max_tokens=req.max_tokens,
                    temperature=req.temperature,
                    top_p=0.9 if req.temperature > 0 else 1.0,
                )
            text = resp["choices"][0]["message"]["content"].strip()

        latency_ms = (time.perf_counter() - t0) * 1000.0
        metrics = score_output(req, text, latency_ms)
        return text, user_prompt, metrics

    def stream(self, req: GenerateRequest) -> Iterator[dict[str, Any]]:
        """Yield incremental token chunks followed by a final grounding metrics event."""
        row = build_row_dict(req)
        user_prompt = format_user_prompt(row)
        t0 = time.perf_counter()

        if self.backend_mode == "mock":
            text = self._mock_generate(req)
            for word in text.split(" "):
                yield {"type": "token", "content": word + " "}
                time.sleep(0.015)
            latency_ms = (time.perf_counter() - t0) * 1000.0
            metrics = score_output(req, text, latency_ms)
            yield {
                "type": "done",
                "description": text,
                "prompt_used": user_prompt,
                "backend": self.backend_mode,
                "metrics": metrics.model_dump(),
            }
            return

        self.ensure_loaded()
        chunks: list[str] = []
        with self._lock:
            stream_iter = self._llm.create_chat_completion(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=req.max_tokens,
                temperature=req.temperature,
                top_p=0.9 if req.temperature > 0 else 1.0,
                stream=True,
            )
            for chunk in stream_iter:
                delta = chunk["choices"][0]["delta"].get("content")
                if delta:
                    chunks.append(delta)
                    yield {"type": "token", "content": delta}

        full_text = "".join(chunks).strip()
        latency_ms = (time.perf_counter() - t0) * 1000.0
        metrics = score_output(req, full_text, latency_ms)
        yield {
            "type": "done",
            "description": full_text,
            "prompt_used": user_prompt,
            "backend": self.backend_mode,
            "metrics": metrics.model_dump(),
        }
