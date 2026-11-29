"""Grounding and quality metrics computed strictly against model input fields."""

from __future__ import annotations

import re

import pandas as pd

from product_description_llm.cleaning import squash_alnum
from product_description_llm.extractors import format_specs_text

STOPWORDS = set(
    "the a an and or of for to in on with is are this that your you it its be as by at from can".split()
)


def _content_words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOPWORDS}


def _all_numbers(text: str) -> set[str]:
    return set(re.findall(r"\d+(?:\.\d+)?", text.lower()))


def _code_tokens(text: str) -> set[str]:
    return {
        tok
        for tok in re.findall(r"\b(?=\w*\d)\w[\w\-\.]*\b", text.lower())
        if len(squash_alnum(tok)) >= 3
    }


def _ngrams(text: str, n: int = 4) -> set[tuple[str, ...]]:
    words = text.lower().split()
    return {tuple(words[i : i + n]) for i in range(max(0, len(words) - n + 1))}


def compute_grounding_metrics(row: pd.Series) -> pd.Series:
    """Score description grounding strictly against the saved model input columns."""
    specs_text = format_specs_text(row["specs"])
    input_text = " ".join(
        [
            row["title"],
            " ".join(row["features"]),
            row["brand"],
            row["part_number"],
            row["model_number"],
            row["product_type"],
            row["material"],
            row["color"],
            specs_text,
        ]
    )
    desc = row["description"]
    tokens = desc.split()
    n_words = float(len(tokens))

    desc_words = _content_words(desc)
    inp_words = _content_words(input_text)
    word_ground = len(desc_words & inp_words) / len(desc_words) if desc_words else 0.0

    desc_nums = _all_numbers(desc)
    inp_nums = _all_numbers(input_text)
    num_ground_plain = len(desc_nums & inp_nums) / len(desc_nums) if desc_nums else 1.0

    desc_codes = _code_tokens(desc)
    inp_squashed = squash_alnum(input_text)
    num_ground_codes = (
        sum(squash_alnum(code) in inp_squashed for code in desc_codes) / len(desc_codes)
        if desc_codes
        else 1.0
    )

    desc_grams = _ngrams(desc)
    inp_grams = _ngrams(input_text)
    copy_ratio = len(desc_grams & inp_grams) / len(desc_grams) if desc_grams else 0.0

    num_ratio = sum(any(ch.isdigit() for ch in tok) for tok in tokens) / max(len(tokens), 1)
    non_ascii = sum(ord(ch) > 127 for ch in desc) / max(len(desc), 1)

    return pd.Series(
        {
            "n_words": n_words,
            "word_ground": word_ground,
            "num_ground": min(num_ground_plain, num_ground_codes),
            "copy_ratio": copy_ratio,
            "num_ratio": num_ratio,
            "non_ascii": non_ascii,
            "same_as_title": float(desc.lower() == row["title"].lower()),
        }
    )
