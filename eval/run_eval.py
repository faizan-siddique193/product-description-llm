"""Run Groundwork model evaluation and write eval/results/<model_version>.json."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, cast

from product_description_llm.config import DEFAULT_MODEL_ID
from product_description_llm.evaluator import (
    DEFAULT_ADAPTER_REPO,
    generate_batch_predictions,
    load_finetuned_model,
    score_generated_description,
)
from product_description_llm.scoring import verify_description

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASELINE_PATH = REPO_ROOT / "eval" / "baseline.json"
DEFAULT_RESULTS_DIR = REPO_ROOT / "eval" / "results"
DEFAULT_LOCAL_DATASET = (
    REPO_ROOT / "packages" / "ml" / "src" / "product_description_llm" / "data"
    / "amazon_appliances_curated"
)

INPUT_KEYS = (
    "parent_asin",
    "title",
    "brand",
    "product_type",
    "part_number",
    "model_number",
    "material",
    "color",
    "specs_text",
    "features",
)


def load_eval_rows(
    dataset_path: Path | None = None,
    dataset_repo: str = "EngFaizan/amazon-appliances-descriptions-clean",
    split: str = "test",
    subset: int | None = None,
    fixtures_path: Path | None = None,
) -> list[dict[str, Any]]:
    """Load evaluation rows from a JSON fixture list, disk DatasetDict, or HF Hub."""
    if fixtures_path is not None:
        rows: list[dict[str, Any]] = json.loads(fixtures_path.read_text(encoding="utf-8"))
        return rows[:subset] if subset is not None else rows

    from datasets import load_dataset, load_from_disk

    if dataset_path is not None and dataset_path.exists():
        ds_obj: Any = load_from_disk(str(dataset_path))
        split_ds = ds_obj[split] if hasattr(ds_obj, "keys") and split in ds_obj else ds_obj
    else:
        split_ds = load_dataset(dataset_repo, split=split)

    rows = [dict(r) for r in split_ds]
    return rows[:subset] if subset is not None else rows


def _generate_with_transformers(
    rows: list[dict[str, Any]],
    model_id: str,
    adapter_repo: str | None,
    batch_size: int,
    max_new_tokens: int,
    mode: str,
) -> list[str]:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_id)
    if tokenizer.pad_token is None:
        tokenizer.pad_token = tokenizer.eos_token

    if adapter_repo:
        model: Any = load_finetuned_model(base_model_id=model_id, adapter_id_or_path=adapter_repo)
    else:
        dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32
        device_map: Any = "auto" if torch.cuda.is_available() else None
        model = AutoModelForCausalLM.from_pretrained(model_id, dtype=dtype, device_map=device_map)
        model.eval()

    do_sample = mode == "varied"
    return generate_batch_predictions(
        model=model,
        tokenizer=tokenizer,
        rows=rows,
        batch_size=batch_size,
        max_new_tokens=max_new_tokens,
        do_sample=do_sample,
        temperature=0.3 if do_sample else 0.0,
        top_p=0.9,
    )


def _generate_with_gradio_endpoint(
    rows: list[dict[str, Any]],
    endpoint: str,
    batch_size: int,
    max_new_tokens: int,
    mode: str,
) -> list[str]:
    from gradio_client import Client

    client = Client(endpoint)
    temperature = 0.3 if mode == "varied" else 0.0
    outputs: list[str] = []
    for start in range(0, len(rows), batch_size):
        chunk = rows[start : start + batch_size]
        payload = [{k: row.get(k) for k in INPUT_KEYS if k in row} for row in chunk]
        raw_result = client.predict(
            json.dumps(payload),
            max_new_tokens,
            temperature,
            api_name="/generate_batch",
        )
        decoded = json.loads(str(raw_result))
        if not isinstance(decoded, list) or len(decoded) != len(chunk):
            raise RuntimeError(f"Unexpected response length from {endpoint}")
        outputs.extend(str(text) for text in decoded)
    return outputs


def _generate_mock(rows: list[dict[str, Any]]) -> list[str]:
    """Offline grounded mock generator for local CLI testing."""
    outputs: list[str] = []
    for row in rows:
        parts = [f"{row.get('title', 'Appliance part')}."]
        if row.get("brand"):
            parts.append(f"Brand: {row['brand']}.")
        if row.get("part_number"):
            parts.append(f"Part number {row['part_number']}.")
        if row.get("features"):
            parts.append(" ".join(str(feat) for feat in list(row["features"])[:2]))
        outputs.append(" ".join(parts).strip())
    return outputs


def build_eval_report(
    rows: list[dict[str, Any]],
    outputs: list[str],
    model_version: str,
    runtime: str,
    mode: str,
    max_new_tokens: int,
    base_outputs: list[str] | None = None,
) -> dict[str, Any]:
    """Compute eval/README.md schema report using packages/ml evaluator and scoring."""
    if len(rows) != len(outputs):
        raise ValueError("rows and outputs lengths must match")

    samples: list[dict[str, Any]] = []
    word_grounds: list[float] = []
    num_grounds: list[float] = []
    perfect_nums: list[float] = []
    rouge_ls: list[float] = []
    copy_ratios: list[float] = []
    n_words_list: list[int] = []

    for idx, (row, output) in enumerate(zip(rows, outputs)):
        scored = score_generated_description(row, output)
        verdict_info = verify_description(row, output)
        sample_metrics = {
            "word_ground": round(float(scored["word_ground"]), 4),
            "num_ground": round(float(scored["num_ground"]), 4),
            "rouge_l": round(float(scored["rouge_l"]), 4),
            "copy_ratio": round(float(scored["copy_ratio"]), 4),
            "n_words": int(scored["n_words"]),
        }
        word_grounds.append(sample_metrics["word_ground"])
        num_grounds.append(sample_metrics["num_ground"])
        perfect_nums.append(1.0 if sample_metrics["num_ground"] == 1.0 else 0.0)
        rouge_ls.append(sample_metrics["rouge_l"])
        copy_ratios.append(sample_metrics["copy_ratio"])
        n_words_list.append(int(sample_metrics["n_words"]))

        samples.append(
            {
                "id": str(row.get("parent_asin", f"row-{idx}")),
                "input": {k: row[k] for k in INPUT_KEYS if k in row},
                "reference": str(row.get("description", "")),
                "output": output,
                "base_output": base_outputs[idx] if base_outputs else "",
                "metrics": sample_metrics,
                "verdict": str(verdict_info["verdict"]),
            }
        )

    n = len(samples)
    metrics_summary = {
        "word_ground": round(sum(word_grounds) / n, 4) if n else 0.0,
        "num_ground": round(sum(num_grounds) / n, 4) if n else 0.0,
        "perfect_num_rate": round(sum(perfect_nums) / n, 4) if n else 0.0,
        "rouge_l": round(sum(rouge_ls) / n, 4) if n else 0.0,
        "copy_ratio": round(sum(copy_ratios) / n, 4) if n else 0.0,
        "mean_words": round(sum(n_words_list) / n, 1) if n else 0.0,
    }

    return {
        "model_version": model_version,
        "runtime": runtime,
        "n": n,
        "decoding": {
            "mode": mode,
            "max_new_tokens": max_new_tokens,
        },
        "metrics": metrics_summary,
        "samples": samples,
    }


def check_regression_gate(
    metrics: dict[str, Any],
    baseline_path: Path = DEFAULT_BASELINE_PATH,
) -> list[str]:
    """Return regression failures compared against eval/baseline.json thresholds."""
    baseline: dict[str, Any] = json.loads(baseline_path.read_text(encoding="utf-8"))
    thresholds = cast(dict[str, float], baseline.get("regression_thresholds", {}))
    failures: list[str] = []

    checks = [
        ("word_ground", "min_word_ground"),
        ("num_ground", "min_num_ground"),
        ("perfect_num_rate", "min_perfect_num_rate"),
        ("rouge_l", "min_rouge_l"),
    ]
    for metric_key, threshold_key in checks:
        min_val = thresholds.get(threshold_key)
        actual = float(metrics.get(metric_key, 0.0))
        if min_val is not None and actual < float(min_val):
            failures.append(f"{metric_key}={actual:.4f} below minimum {float(min_val):.4f}")
    return failures


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Evaluate a Groundwork model or endpoint and write eval/results JSON."
    )
    parser.add_argument("--model-version", default="merged-bf16-2026-12")
    parser.add_argument(
        "--runtime",
        choices=["transformers", "gradio_endpoint", "mock"],
        default="transformers",
    )
    parser.add_argument("--model-id", default=DEFAULT_MODEL_ID)
    parser.add_argument(
        "--adapter-repo",
        default="",
        help=f"Optional LoRA adapter repo (e.g. {DEFAULT_ADAPTER_REPO}). Leave empty for merged.",
    )
    parser.add_argument("--endpoint", default="", help="Gradio Space URL for gradio_endpoint mode.")
    parser.add_argument(
        "--dataset-path",
        type=Path,
        default=DEFAULT_LOCAL_DATASET if DEFAULT_LOCAL_DATASET.exists() else None,
    )
    parser.add_argument(
        "--dataset-repo",
        default="EngFaizan/amazon-appliances-descriptions-clean",
    )
    parser.add_argument("--fixtures-path", type=Path, default=None)
    parser.add_argument("--split", default="test")
    parser.add_argument("--subset", type=int, default=None)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--mode", choices=["greedy", "varied"], default="greedy")
    parser.add_argument("--max-new-tokens", type=int, default=256)
    parser.add_argument("--output", type=Path, default=None)
    parser.add_argument("--baseline", type=Path, default=DEFAULT_BASELINE_PATH)
    parser.add_argument("--skip-gate", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if args.endpoint and args.runtime == "transformers":
        args.runtime = "gradio_endpoint"

    rows = load_eval_rows(
        dataset_path=args.dataset_path,
        dataset_repo=args.dataset_repo,
        split=args.split,
        subset=args.subset,
        fixtures_path=args.fixtures_path,
    )

    if args.runtime == "mock":
        outputs = _generate_mock(rows)
    elif args.runtime == "gradio_endpoint":
        if not args.endpoint:
            raise ValueError("--endpoint is required when --runtime gradio_endpoint is selected")
        outputs = _generate_with_gradio_endpoint(
            rows=rows,
            endpoint=args.endpoint,
            batch_size=args.batch_size,
            max_new_tokens=args.max_new_tokens,
            mode=args.mode,
        )
    else:
        outputs = _generate_with_transformers(
            rows=rows,
            model_id=args.model_id,
            adapter_repo=args.adapter_repo or None,
            batch_size=args.batch_size,
            max_new_tokens=args.max_new_tokens,
            mode=args.mode,
        )

    report = build_eval_report(
        rows=rows,
        outputs=outputs,
        model_version=args.model_version,
        runtime=args.runtime,
        mode=args.mode,
        max_new_tokens=args.max_new_tokens,
    )

    output_path = args.output or (DEFAULT_RESULTS_DIR / f"{args.model_version}.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"Wrote {output_path} ({report['n']} samples)")
    print(json.dumps(report["metrics"], indent=2))

    if not args.skip_gate and args.baseline.exists():
        failures = check_regression_gate(report["metrics"], baseline_path=args.baseline)
        if failures:
            print("Regression gate FAILED:")
            for msg in failures:
                print(f"  - {msg}")
            return 1
        print("Regression gate passed.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
