"""Grounding and quality metrics computed strictly against model input fields."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any, cast

import pandas as pd

from product_description_llm.cleaning import squash_alnum
from product_description_llm.extractors import format_specs_text

STOPWORDS = set(
    "the a an and or of for to in on with is are this that your you it its be as by at from can"
    .split()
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
    raw = cast(Mapping[str, Any], row)
    specs_text = format_specs_text(cast(dict[str, str], raw["specs"]))
    title = str(raw["title"])
    features = [str(feat) for feat in cast(list[Any], raw["features"])]
    input_text = " ".join(
        [
            title,
            " ".join(features),
            str(raw["brand"]),
            str(raw["part_number"]),
            str(raw["model_number"]),
            str(raw["product_type"]),
            str(raw["material"]),
            str(raw["color"]),
            specs_text,
        ]
    )
    desc = str(raw["description"])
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
            "same_as_title": float(desc.lower() == title.lower()),
        }
    )


MATERIAL_VOCAB = (
    "stainless steel",
    "silicone",
    "aluminum",
    "aluminium",
    "plastic",
    "rubber",
    "glass",
    "ceramic",
    "copper",
    "brass",
    "wood",
    "acrylic",
    "nylon",
    "cast iron",
)

UNSUPPORTED_CLAIM_RE = re.compile(
    r"\b(?:includes?\s+(?:free\s+)?(?:guidebook|manual|batteries|bonus|gift|accessories)|"
    r"comes\s+with\s+(?:a\s+)?(?:free|bonus)|"
    r"lifetime\s+warranty|"
    r"(?:\d+[- ]year|\d+[- ]month)\s+warranty)\b",
    re.I,
)


def _combined_input_text(row: dict[str, Any]) -> str:
    specs_val = row.get("specs_text") or (
        format_specs_text(row["specs"]) if isinstance(row.get("specs"), dict) else ""
    )
    return " ".join(
        [
            str(row.get("title", "")),
            " ".join(row.get("features") or []),
            str(row.get("brand", "")),
            str(row.get("part_number", "")),
            str(row.get("model_number", "")),
            str(row.get("product_type", "")),
            str(row.get("material", "")),
            str(row.get("color", "")),
            str(specs_val),
        ]
    )


def find_ungrounded_numbers(row: dict[str, Any], description: str) -> list[str]:
    """Return numeric tokens in description absent from the provided input fields."""
    inp = _combined_input_text(row)
    inp_nums = _all_numbers(inp)
    inp_squashed = squash_alnum(inp)

    missing: list[str] = []
    for num in sorted(_all_numbers(description)):
        if num not in inp_nums:
            missing.append(num)
    for code in sorted(_code_tokens(description)):
        if squash_alnum(code) not in inp_squashed and code not in missing:
            missing.append(code)
    return missing


def check_material_and_claim_consistency(
    row: dict[str, Any], description: str
) -> dict[str, list[str]]:
    """Detect material mismatches or unverified accessory/warranty claims."""
    inp_lower = _combined_input_text(row).lower()
    desc_lower = description.lower()

    material_issues: list[str] = []
    for mat in MATERIAL_VOCAB:
        if re.search(rf"\b{re.escape(mat)}\b", desc_lower) and not re.search(
            rf"\b{re.escape(mat)}\b", inp_lower
        ):
            material_issues.append(f"Unsupported material '{mat}' not present in input specs")

    claim_issues: list[str] = []
    for match in UNSUPPORTED_CLAIM_RE.finditer(description):
        phrase = match.group(0)
        if phrase.lower() not in inp_lower:
            claim_issues.append(f"Unsupported claim '{phrase}' not present in input specs")

    return {"material_issues": material_issues, "claim_issues": claim_issues}


def compute_attribute_coverage(
    row: dict[str, Any], description: str
) -> tuple[dict[str, bool], float]:
    """Check which non-empty structured attributes are surfaced in the description."""
    desc_lower = description.lower()
    desc_words = _content_words(description)
    desc_squashed = squash_alnum(description)

    coverage: dict[str, bool] = {}
    for key in ("brand", "part_number", "model_number", "material", "color"):
        val = str(row.get(key, "")).strip()
        if not val:
            continue
        if key in ("part_number", "model_number"):
            coverage[key] = squash_alnum(val) in desc_squashed
        else:
            val_words = _content_words(val)
            coverage[key] = val.lower() in desc_lower or (
                bool(val_words) and val_words.issubset(desc_words)
            )

    specs_text = str(row.get("specs_text", "")).strip()
    if specs_text:
        spec_nums = _all_numbers(specs_text)
        spec_words = _content_words(specs_text)
        if spec_nums:
            coverage["specs"] = bool(spec_nums & _all_numbers(description))
        elif spec_words:
            coverage["specs"] = bool(spec_words & desc_words)

    ratio = sum(coverage.values()) / len(coverage) if coverage else 1.0
    return coverage, round(ratio, 4)


_HTML_OR_MD_RE = re.compile(r"(?:<[^>]+>|^\s{0,3}(?:#{1,6}\s|[-*+]\s|```)|\*\*[^*]+\*\*)", re.M)


def verify_description(row: dict[str, Any], description: str) -> dict[str, Any]:
    """Evaluate V1-V4 verification rules and return verdict plus structured reasons."""
    text = str(description or "").strip()
    ungrounded_numbers = find_ungrounded_numbers(row, text)

    specs_obj = (
        row["specs"]
        if isinstance(row.get("specs"), dict)
        else {"specs": str(row.get("specs_text", ""))}
    )
    metrics_dict = cast(
        dict[str, Any],
        compute_grounding_metrics(
            pd.Series(
                {
                    "title": str(row.get("title", "")),
                    "features": list(row.get("features") or []),
                    "brand": str(row.get("brand", "")),
                    "part_number": str(row.get("part_number", "")),
                    "model_number": str(row.get("model_number", "")),
                    "product_type": str(row.get("product_type", "")),
                    "material": str(row.get("material", "")),
                    "color": str(row.get("color", "")),
                    "specs": specs_obj,
                    "description": text,
                }
            )
        ).to_dict(),
    )
    word_ground = float(metrics_dict["word_ground"])
    num_ground = float(metrics_dict["num_ground"])
    copy_ratio = float(metrics_dict["copy_ratio"])
    n_words = int(metrics_dict["n_words"])

    reasons: list[str] = []
    verdict = "verified"

    if ungrounded_numbers:
        verdict = "blocked"
        reasons.append(f"V1 ungrounded numbers/codes: {', '.join(ungrounded_numbers)}")
    if word_ground < 0.85:
        if verdict == "verified":
            verdict = "review"
        reasons.append(f"V2 word_ground {word_ground:.2f} < 0.85")
    if n_words < 25 or n_words > 180:
        if verdict == "verified":
            verdict = "review"
        reasons.append(f"V3 word count {n_words} outside 25-180")
    if "\n" in text or bool(_HTML_OR_MD_RE.search(text)):
        if verdict == "verified":
            verdict = "review"
        reasons.append("V4 must be a single plain-text paragraph without Markdown or HTML")

    return {
        "verdict": verdict,
        "reasons": reasons,
        "ungrounded_numbers": ungrounded_numbers,
        "word_ground": round(word_ground, 4),
        "num_ground": round(num_ground, 4),
        "copy_ratio": round(copy_ratio, 4),
        "n_words": n_words,
    }


