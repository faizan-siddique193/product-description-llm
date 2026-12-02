"""Deterministic offline mock LLM used by tests instead of the live ZeroGPU Space."""

from __future__ import annotations

import json
from typing import Any

from product_description_llm.formatting import build_messages


def mock_generate_one(product: dict[str, Any]) -> str:
    """Return a grounded mock description using only fields from product."""
    # Ensure prompt construction always goes through packages/ml parity builder.
    messages = build_messages(product)
    if len(messages) != 2:
        raise ValueError("build_messages must return system and user messages")

    title = str(product.get("title") or "Appliance part").strip()
    brand = str(product.get("brand") or "").strip()
    part_number = str(product.get("part_number") or "").strip()
    model_number = str(product.get("model_number") or "").strip()
    material = str(product.get("material") or "").strip()
    color = str(product.get("color") or "").strip()
    features = [str(f).strip() for f in (product.get("features") or []) if str(f).strip()]

    sentences: list[str] = []
    if brand and not title.lower().startswith(brand.lower()):
        lead = f"The {brand} {title}".strip()
    else:
        lead = title
    if part_number:
        lead = f"{lead} (part number {part_number})"
    if model_number:
        lead = f"{lead} for model {model_number}"
    sentences.append(f"{lead}.")

    if material or color:
        attrs = " and ".join(part for part in [color, material] if part)
        sentences.append(f"Constructed in {attrs}.")

    if features:
        sentences.append(features[0].rstrip(".") + ".")

    return " ".join(sentences)


class MockInferenceClient:
    """Offline drop-in replacement for the Hugging Face Space generate_batch endpoint."""

    def generate_batch(
        self,
        items_json: str,
        max_new_tokens: int = 256,
        temperature: float = 0.0,
    ) -> str:
        """Generate grounded mock descriptions for a JSON list of product dicts."""
        del max_new_tokens, temperature
        items: list[dict[str, Any]] = json.loads(items_json)
        results = [mock_generate_one(item) for item in items]
        return json.dumps(results)
