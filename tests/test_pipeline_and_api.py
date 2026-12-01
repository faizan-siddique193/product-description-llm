"""Automated tests for curation, compliance linter, auto-repair, and FastAPI endpoints."""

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

from backend.app import app, engine
from product_description_llm.cleaning import clean_description, clean_features
from product_description_llm.compliance import audit_marketplace_compliance
from product_description_llm.evaluator import rouge_l_f1
from product_description_llm.extractors import extract_product_fields
from product_description_llm.scoring import (
    check_material_and_claim_consistency,
    compute_attribute_coverage,
)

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


def test_marketplace_compliance_linter_flags_blockers_and_fluff() -> None:
    report = audit_marketplace_compliance(
        "Best seller! 100% safe plastic bracket with lifetime warranty. Contact us at https://example.com"
    )
    assert report.passed is False
    phrases = {v.phrase.lower() for v in report.violations}
    assert "best seller" in phrases
    assert "100% safe" in phrases
    assert "lifetime warranty" in phrases
    assert "contact us" in phrases


def test_material_consistency_and_attribute_coverage() -> None:
    row = {
        "title": "LASCO 37-2201 Mounting Bracket",
        "brand": "LASCO",
        "part_number": "37-2201",
        "material": "Plastic",
        "color": "White",
        "specs_text": "dimensions: 2 inches",
        "features": ["Fits 2-Inch ice maker filters"],
    }
    bad_desc = "LASCO 37-2201 silicone bracket in White. Fits 2-Inch filters and includes guidebook."
    issues = check_material_and_claim_consistency(row, bad_desc)
    assert any("silicone" in m for m in issues["material_issues"])
    assert any("includes guidebook" in c.lower() for c in issues["claim_issues"])

    coverage, ratio = compute_attribute_coverage(row, "LASCO 37-2201 Plastic bracket in White, 2 inches.")
    assert coverage["brand"] is True
    assert coverage["part_number"] is True
    assert coverage["material"] is True
    assert coverage["color"] is True
    assert coverage["specs"] is True
    assert ratio == 1.0


def test_api_health_and_presets() -> None:
    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    presets = client.get("/api/presets")
    assert presets.status_code == 200
    assert len(presets.json()) >= 3


def test_api_generate_stream_and_auto_repair(monkeypatch) -> None:
    payload = {
        "title": "GE WE11M23 Heating Element Assembly",
        "brand": "GE",
        "product_type": "Heating Elements",
        "part_number": "WE11M23",
        "material": "Metal",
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
    assert data["metrics"]["verdict"] == "VERIFIED_SAFE"

    # Simulate an ungrounded/non-compliant draft and verify auto-repair kicks in
    original_mock = engine._mock_generate
    monkeypatch.setattr(
        engine,
        "_mock_generate",
        lambda _req: "Best seller! 100% safe silicone GE WE11M23 element. Fits 999 inches.",
    )
    repaired_resp = client.post("/api/generate", json=payload)
    assert repaired_resp.status_code == 200
    repaired_data = repaired_resp.json()
    assert repaired_data["metrics"]["repair_applied"] is True
    assert len(repaired_data["metrics"]["repaired_issues"]) >= 2

    monkeypatch.setattr(engine, "_mock_generate", original_mock)

    stream_resp = client.post("/api/generate/stream", json=payload)
    assert stream_resp.status_code == 200
    events = [
        json.loads(line.removeprefix("data: ").strip())
        for line in stream_resp.text.splitlines()
        if line.startswith("data: ")
    ]
    assert any(e["type"] == "token" for e in events)
    assert events[-1]["type"] == "done"
    assert events[-1]["metrics"]["verdict"] == "VERIFIED_SAFE"


def test_api_audit_existing_listing() -> None:
    resp = client.post(
        "/api/audit",
        json={
            "title": "LASCO 37-2201 Mounting Bracket",
            "brand": "LASCO",
            "part_number": "37-2201",
            "material": "Plastic",
            "features": ["Fits 2-Inch ice maker filters"],
            "description": "Best seller! 100% safe silicone bracket with lifetime warranty. Fits 99-Inch filters.",
        },
    )
    assert resp.status_code == 200
    metrics = resp.json()["metrics"]
    assert metrics["compliance_passed"] is False
    assert metrics["verdict"] == "NEEDS_REVIEW"
    assert len(metrics["violations"]) >= 3
    assert len(metrics["material_issues"]) >= 1


def test_api_batch_csv_stream() -> None:
    csv_body = (
        "title,brand,part_number,material,features,description\n"
        '"GE WE11M23 Heating Element","GE","WE11M23","Metal","Generates dryer heat|Includes housing",""\n'
        '"LASCO 37-2201 Bracket","LASCO","37-2201","Plastic","Fits 2-Inch filters","Best seller! 100% safe silicone bracket."\n'
    )
    resp = client.post(
        "/api/batch/stream",
        files={"file": ("catalog.csv", csv_body.encode("utf-8"), "text/csv")},
    )
    assert resp.status_code == 200
    events = [
        json.loads(line.removeprefix("data: ").strip())
        for line in resp.text.splitlines()
        if line.startswith("data: ")
    ]
    row_events = [e for e in events if e["type"] == "row"]
    assert len(row_events) == 2
    assert row_events[0]["result"]["source_action"] == "generated"
    assert row_events[1]["result"]["source_action"] == "repaired_existing"
    assert events[-1]["type"] == "done"
    assert events[-1]["total"] == 2


def test_api_rejects_empty_features() -> None:
    resp = client.post(
        "/api/generate",
        json={"title": "Valid Product Title", "features": ["   "]},
    )
    assert resp.status_code == 422
