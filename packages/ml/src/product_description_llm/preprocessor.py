"""Data curation pipeline orchestrator for Amazon Reviews 2023 (Appliances)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, cast

import pandas as pd
from datasets import Dataset
from sklearn.model_selection import GroupShuffleSplit

from product_description_llm.cleaning import (
    RESELLER_TEMPLATE_BRANDS,
    WHOLE_DESC_TEMPLATE_RE,
    clean_description,
    clean_features,
    normalize_text,
    squash_alnum,
)
from product_description_llm.config import DEFAULT_DATA_DIR, CurationConfig
from product_description_llm.extractors import (
    extract_leaf_category,
    extract_product_fields,
    format_specs_text,
    parse_details,
)
from product_description_llm.io import load_raw_appliances, save_curated_dataset
from product_description_llm.scoring import compute_grounding_metrics


def curate_dataframe(
    raw_ds: Dataset, cfg: CurationConfig | None = None
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Run cleaning, spec extraction, grounding filters, deduplication, and brand capping."""
    cfg = cfg or CurationConfig()
    stats: dict[str, int] = {}

    cols = ["parent_asin", "title", "features", "description", "store", "categories", "details"]
    df = raw_ds.select_columns([c for c in cols if c in raw_ds.column_names]).to_pandas()
    stats["raw_rows"] = len(df)

    df["title"] = df["title"].map(lambda t: normalize_text(t).rstrip("…").strip())
    df["features"] = df["features"].map(
        lambda f: clean_features(f, max_bullets=cfg.max_features, max_words=cfg.max_feature_words)
    )
    df["description"] = df["description"].map(clean_description)
    df["product_type"] = df["categories"].map(extract_leaf_category)

    parsed_details = df["details"].map(parse_details)
    extracted = pd.DataFrame(
        [extract_product_fields(det, st) for det, st in zip(parsed_details, df["store"])],
        index=df.index,
    )
    df = pd.concat([df, extracted], axis=1)
    df["specs_text"] = df["specs"].map(format_specs_text)

    df["title_w"] = df["title"].str.split().str.len().fillna(0)
    df["desc_w"] = df["description"].str.split().str.len().fillna(0)

    # Stage 1: structural & template pre-filters
    pre_mask = (
        df["title_w"].ge(cfg.min_title_words)
        & df["features"].map(len).ge(cfg.min_features)
        & df["desc_w"].between(cfg.min_desc_words, cfg.max_desc_words)
        & ~df["brand"].str.lower().isin(RESELLER_TEMPLATE_BRANDS)
        & ~df["description"].str.contains(WHOLE_DESC_TEMPLATE_RE)
    )
    pool = df[pre_mask].copy()
    stats["after_structural_prefilter"] = len(pool)

    # Stage 2: strict grounding against saved inputs
    metrics = pool.apply(compute_grounding_metrics, axis=1)
    pool = pd.concat([pool, metrics], axis=1)

    rules = [
        (
            "has_real_words",
            lambda p: p["description"].str.count(r"[A-Za-z]{3,}") >= cfg.min_alpha_words,
        ),
        ("mostly_ascii", lambda p: p["non_ascii"] <= cfg.max_non_ascii_ratio),
        ("not_number_dump", lambda p: p["num_ratio"] <= cfg.max_num_ratio),
        ("not_title_echo", lambda p: p["same_as_title"] == 0),
        ("numbers_grounded", lambda p: p["num_ground"] >= cfg.min_num_ground),
        ("words_grounded", lambda p: p["word_ground"] >= cfg.min_word_ground),
        ("not_verbatim_copy", lambda p: p["copy_ratio"] <= cfg.max_copy_ratio),
    ]
    for name, rule_fn in rules:
        pool = cast(pd.DataFrame, pool[rule_fn(pool)])
        stats[f"after_{name}"] = len(pool)

    # Stage 3: quality-ranked deduplication on normalized description & title
    pool = pool.copy()
    pool["desc_key"] = cast(pd.Series, pool["description"]).map(squash_alnum)
    pool["title_key"] = cast(pd.Series, pool["title"]).map(squash_alnum)
    brand_s = cast(pd.Series, pool["brand"]).str.lower()
    desc_prefix = cast(pd.Series, pool["desc_key"]).str[:80]
    pool["brand_prefix_key"] = brand_s + "::" + desc_prefix
    pool["quality_score"] = (
        pool["word_ground"]
        + 0.15 * (pool["product_type"] != "").astype(float)
        + 0.10 * (pool["specs_text"] != "").astype(float)
        - 0.30 * pool["copy_ratio"]
    )
    pool = (
        cast(Any, pool)
        .sort_values("quality_score", ascending=False)
        .drop_duplicates("desc_key")
        .drop_duplicates("title_key")
        .drop_duplicates("brand_prefix_key")
    )
    stats["after_deduplication"] = len(pool)

    # Stage 4: cap per brand & enforce target dataset ceiling
    pool = cast(pd.DataFrame, pool.groupby("brand", group_keys=False).head(cfg.max_per_brand))
    stats["after_brand_cap"] = len(pool)

    if len(pool) > cfg.target_max_rows:
        pool = pool.sample(n=cfg.target_max_rows, random_state=cfg.seed)
    stats["final_curated_rows"] = len(pool)

    return pool.reset_index(drop=True), stats


def split_curated_dataframe(
    pool: pd.DataFrame, cfg: CurationConfig | None = None
) -> dict[str, pd.DataFrame]:
    """Create leakage-free 80/10/10 train/validation/test splits."""
    cfg = cfg or CurationConfig()
    groups = pool["desc_key"].astype("string")

    gss_test = GroupShuffleSplit(n_splits=1, test_size=cfg.test_fraction, random_state=cfg.seed)
    train_val_idx, test_idx = next(gss_test.split(pool, groups=groups))
    train_val = pool.iloc[train_val_idx].reset_index(drop=True)
    test_df = pool.iloc[test_idx].reset_index(drop=True)

    val_rel = cfg.val_fraction / (1.0 - cfg.test_fraction)
    gss_val = GroupShuffleSplit(n_splits=1, test_size=val_rel, random_state=cfg.seed)
    train_val_groups = train_val["desc_key"].astype("string")
    train_idx, val_idx = next(gss_val.split(train_val, groups=train_val_groups))

    return {
        "train": train_val.iloc[train_idx].reset_index(drop=True),
        "validation": train_val.iloc[val_idx].reset_index(drop=True),
        "test": test_df,
    }


def run_curation(
    output_dir: Path = DEFAULT_DATA_DIR,
    local_files_only: bool = False,
    cfg: CurationConfig | None = None,
) -> dict[str, Any]:
    """Execute full curation pipeline and return summary statistics."""
    raw_ds = load_raw_appliances(local_files_only=local_files_only)
    pool, stats = curate_dataframe(raw_ds, cfg=cfg)
    splits = split_curated_dataframe(pool, cfg=cfg)
    hf_dir = save_curated_dataset(splits, output_dir=output_dir)
    return {
        "stats": stats,
        "split_sizes": {k: len(v) for k, v in splits.items()},
        "unique_brands": int(cast(pd.Series, pool["brand"]).nunique()),
        "hf_dir": str(hf_dir),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Curate Amazon Appliances 2023 data for Qwen QLoRA."
    )
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_DATA_DIR)
    parser.add_argument(
        "--local-only",
        action="store_true",
        help="Use cached HF Hub parquet without network.",
    )
    parser.add_argument("--max-per-brand", type=int, default=45)
    parser.add_argument("--target-max-rows", type=int, default=4500)
    args = parser.parse_args()

    cfg = CurationConfig(max_per_brand=args.max_per_brand, target_max_rows=args.target_max_rows)
    summary = run_curation(output_dir=args.output_dir, local_files_only=args.local_only, cfg=cfg)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
