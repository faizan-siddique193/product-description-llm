"""Dataset loading and Hugging Face DatasetDict persistence."""

from __future__ import annotations

import shutil
from pathlib import Path

import pandas as pd
from datasets import Dataset, DatasetDict, load_dataset
from huggingface_hub import hf_hub_download

from product_description_llm.config import (
    DEFAULT_DATA_DIR,
    FINAL_COLUMNS,
    RAW_FILENAME,
    RAW_REPO_ID,
    RAW_REVISION,
)


def load_raw_appliances(local_files_only: bool = False) -> Dataset:
    """Download or load the cached raw Amazon-Reviews-2023 Appliances parquet."""
    dataset_path = hf_hub_download(
        repo_id=RAW_REPO_ID,
        filename=RAW_FILENAME,
        repo_type="dataset",
        revision=RAW_REVISION,
        local_files_only=local_files_only,
    )
    return load_dataset("parquet", data_files=dataset_path, split="train")


def save_curated_dataset(
    splits: dict[str, pd.DataFrame],
    output_dir: Path = DEFAULT_DATA_DIR,
) -> Path:
    """Save curated splits as a framework-agnostic Hugging Face DatasetDict."""
    hf_dir = output_dir / "amazon_appliances_curated"
    tmp_dir = output_dir / ".tmp_amazon_appliances_curated"
    output_dir.mkdir(parents=True, exist_ok=True)
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)

    dd = DatasetDict(
        {
            split_name: Dataset.from_pandas(df[FINAL_COLUMNS], preserve_index=False)
            for split_name, df in splits.items()
        }
    )
    dd.save_to_disk(str(tmp_dir))
    if hf_dir.exists():
        shutil.rmtree(hf_dir)
    tmp_dir.rename(hf_dir)
    return hf_dir
