"""Offline tests for eval/ schema, regression gate, and V1-V4 verification helper."""

from __future__ import annotations

import json
from pathlib import Path

from product_description_llm.scoring import verify_description

from eval.run_eval import build_eval_report, check_regression_gate, main

FIXTURES_PATH = Path(__file__).resolve().parent / "fixtures" / "prompt_parity_20.json"
BASELINE_PATH = Path(__file__).resolve().parents[3] / "eval" / "baseline.json"


def test_baseline_json_matches_expected_schema() -> None:
    baseline = json.loads(BASELINE_PATH.read_text(encoding="utf-8"))
    assert baseline["n"] == 316
    assert baseline["metrics"]["word_ground"] == 0.9486
    assert baseline["metrics"]["num_ground"] == 0.9951
    assert baseline["metrics"]["perfect_num_rate"] == 0.975
    assert baseline["metrics"]["rouge_l"] == 0.4651


def test_verify_description_rules() -> None:
    product = {
        "title": "GE WE12M29 Dryer Drum Drive Belt",
        "brand": "GE",
        "part_number": "WE12M29",
        "features": [
            "Fits 24 inch residential dryer drums and replaces worn drive belts",
            "Delivers consistent drum rotation during everyday laundry drying cycles",
            "Rubber replacement belt built for commercial and home appliance units",
        ],
        "specs_text": "Size: 24 inch, Material: Rubber",
        "material": "Rubber",
    }
    good = (
        "The GE WE12M29 dryer drum drive belt fits 24 inch residential dryer drums and "
        "replaces worn drive belts on home and commercial appliance units. Built with rubber "
        "for consistent drum rotation during everyday laundry drying cycles."
    )
    ok_res = verify_description(product, good)
    assert ok_res["verdict"] == "verified", ok_res["reasons"]

    short_res = verify_description(product, "GE WE12M29 dryer drum drive belt for 24 inch drums.")
    assert short_res["verdict"] == "review"

    md_res = verify_description(product, good + "\n- extra bullet")
    assert md_res["verdict"] == "review"

    blocked = (
        "The GE dryer drum belt part number WE12M29 fits 36 inch drums and 500V systems "
        "for heavy duty residential laundry equipment installations everywhere today."
    )
    blocked_res = verify_description(product, blocked)
    assert blocked_res["verdict"] == "blocked"
    assert blocked_res["ungrounded_numbers"]


def test_run_eval_mock_writes_readme_schema(tmp_path: Path) -> None:
    out_file = tmp_path / "merged-bf16-test.json"
    exit_code = main(
        [
            "--model-version",
            "merged-bf16-test",
            "--runtime",
            "mock",
            "--fixtures-path",
            str(FIXTURES_PATH),
            "--subset",
            "5",
            "--output",
            str(out_file),
            "--skip-gate",
        ]
    )
    assert exit_code == 0
    payload = json.loads(out_file.read_text(encoding="utf-8"))
    assert payload["model_version"] == "merged-bf16-test"
    assert payload["runtime"] == "mock"
    assert payload["n"] == 5
    assert payload["decoding"] == {"mode": "greedy", "max_new_tokens": 256}
    assert set(payload["metrics"]) == {
        "word_ground",
        "num_ground",
        "perfect_num_rate",
        "rouge_l",
        "copy_ratio",
        "mean_words",
    }
    assert len(payload["samples"]) == 5
    sample = payload["samples"][0]
    assert set(sample) == {
        "id",
        "input",
        "reference",
        "output",
        "base_output",
        "metrics",
        "verdict",
    }
    assert sample["verdict"] in {"verified", "review", "blocked"}


def test_regression_gate_detects_drop() -> None:
    passing = {
        "word_ground": 0.94,
        "num_ground": 0.99,
        "perfect_num_rate": 0.97,
        "rouge_l": 0.46,
    }
    assert check_regression_gate(passing, baseline_path=BASELINE_PATH) == []

    failing = {
        "word_ground": 0.80,
        "num_ground": 0.90,
        "perfect_num_rate": 0.85,
        "rouge_l": 0.30,
    }
    failures = check_regression_gate(failing, baseline_path=BASELINE_PATH)
    assert len(failures) == 4


def test_build_eval_report_empty() -> None:
    report = build_eval_report([], [], "m", "mock", "greedy", 256)
    assert report["n"] == 0
    assert report["samples"] == []
