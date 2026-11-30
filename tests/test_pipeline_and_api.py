"""Automated tests for data curation helpers, evaluator metrics, and FastAPI endpoints."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

os.environ["LLM_BACKEND"] = "mock"

from backend.app import app
from product_description_llm.cleaning import clean_description, clean_features
from product_description_llm.evaluator import rouge_l_f1
from product_description_llm.extractors import canonical_brand, extract_product_fields

client = TestClient(app)


def test_cleaning_removes_boilerplate_and_duplicate_chunks() -> None:
    raw_desc = [
        "LASCO 05-2171 Trim Cap for Dishwasher Air Gap.",
        "From the Manufacturer",
        "LASCO 05-2171 Trim Cap for Dishwasher Air Gap.",
        "All brand names and logos are registered trademarks of their respective owners.",
    ]
    cleaned = clean_description(raw_desc)
    assert cleaned == "LASCO 05-2171 Trim Cap for Dishwasher Air Gap."


def test_clean_features_filters_generic_and_warranty() -> None:
    feats = [
        "Easy to use and handle",
        "Backed by a 1 year warranty.",
        "304 Stainless Steel Construction",
        "304 Stainless Steel Construction.",
    ]
    assert clean_features(feats) == ["304 Stainless Steel Construction"]


def test_extract_product_fields_canonicalizes_brand_and_specs() -> None:
    fields = extract_product_fields(
        {
            "Brand": "General Electric",
            "Part Number": "WE11M23",
            "Product Dimensions": "1.5 x 2.5 x 3.5 inches",
            "Best Sellers Rank": "#123 in Appliances",
        },
        store="GE Store",
    )
    assert fields["brand"] == "GE"
    assert fields["part_number"] == "WE11M23"
    assert fields["specs"] == {"dimensions": "1.5 x 2.5 x 3.5 inches"}


def test_rouge_l_f1_bounds() -> None:
    assert rouge_l_f1("exact match test", "exact match test") == 1.0
    assert rouge_l_f1("alpha beta", "gamma delta") == 0.0


def test_api_health_and_presets() -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    presets = client.get("/api/presets")
    assert presets.status_code == 200
    assert len(presets.json()) >= 3


def test_api_generate_and_stream() -> None:
    payload = {
        "title": "GE WE11M23 Heating Element Assembly",
        "brand": "GE",
        "product_type": "Heating Elements",
        "part_number": "WE11M23",
        "features": [
            "Generates dryer heat using genuine OEM construction",
            "Includes heating element and housing",
        ],
        "temperature": 0.0,
    }
    resp = client.post("/api/generate", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert "WE11M23" in data["description"]
    assert data["metrics"]["num_ground"] == 1.0
    assert data["metrics"]["grounding_passed"] is True

    stream_resp = client.post("/api/generate/stream", json=payload)
    assert stream_resp.status_code == 200
    events = [
        json.loads(line.removeprefix("data: ").strip())
        for line in stream_resp.text.splitlines()
        if line.startswith("data: ")
    ]
    assert any(e["type"] == "token" for e in events)
    assert events[-1]["type"] == "done"
    assert events[-1]["metrics"]["num_ground"] == 1.0


def test_api_rejects_empty_features() -> None:
    resp = client.post(
        "/api/generate",
        json={"title": "Valid Product Title", "features": ["   "]},
    )
    assert resp.status_code == 422
