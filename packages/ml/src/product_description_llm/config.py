"""Configuration constants and thresholds for Amazon Appliances data curation."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

RAW_REPO_ID = "McAuley-Lab/Amazon-Reviews-2023"
RAW_FILENAME = "raw_meta_Appliances/full-00000-of-00001.parquet"
RAW_REVISION = "0f22db5a41c7ceb4641d2e5032ca4a404a7c8456"

DEFAULT_DATA_DIR = Path(__file__).resolve().parent / "data"
DEFAULT_HF_REPO_ID = "EngFaizan/amazon-appliances-descriptions-clean"
DEFAULT_MODEL_ID = "Qwen/Qwen3-4B-Instruct-2507"

SYSTEM_PROMPT = (
    "You are an e-commerce copywriter. Write an accurate, natural product "
    "description using only the provided product attributes, specifications, "
    "and key features without inventing unsupported claims or specifications."
)

FINAL_COLUMNS = [
    "parent_asin",
    "title",
    "features",
    "description",
    "brand",
    "part_number",
    "model_number",
    "product_type",
    "material",
    "color",
    "specs_text",
    "n_words",
    "word_ground",
    "num_ground",
    "copy_ratio",
]


@dataclass(frozen=True)
class CurationConfig:
    """Thresholds and split parameters for dataset curation."""

    min_title_words: int = 4
    min_features: int = 2
    max_features: int = 6
    max_feature_words: int = 45
    min_desc_words: int = 25
    max_desc_words: int = 180
    min_alpha_words: int = 15
    max_non_ascii_ratio: float = 0.03
    max_num_ratio: float = 0.20
    min_num_ground: float = 0.85
    min_word_ground: float = 0.36
    max_copy_ratio: float = 0.65
    max_per_brand: int = 45
    target_max_rows: int = 4500
    val_fraction: float = 0.10
    test_fraction: float = 0.10
    seed: int = 42
