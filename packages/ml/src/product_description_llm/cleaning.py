"""Text normalization, boilerplate removal, and feature/description cleaning."""

from __future__ import annotations

import html
import re
import unicodedata
from typing import Any

TAG_RE = re.compile(r"<[^>]+>")
URL_RE = re.compile(r"https?://\S+|www\.\S+")
WS_RE = re.compile(r"\s+")
EMOJI_RE = re.compile(
    r"[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u25A0-\u25FF\u3010\u3011\u200d\ufe0f]"
)
DECOR_RE = re.compile(r"[~★☆♦◆●•►▶✓✔]+")

LEAD_HEAD_RE = re.compile(
    r"^(?:"
    r"p\s*r\s*o\s*d\s*u\s*c\s*t\s+d\s*e\s*s\s*c\s*r\s*i\s*p\s*t\s*i\s*o\s*n|"
    r"from\s+the\s+manufacturer|"
    r"key\s+features|"
    r"features|"
    r"specifications|"
    r"description"
    r")\s*:?\s*",
    re.I,
)
INLINE_HEAD_RE = re.compile(
    r"\b(?:Key\s+Features|Specifications|P\s*r\s*o\s*d\s*u\s*c\s*t\s+D\s*e\s*s\s*c\s*r\s*i\s*p\s*t\s*i\s*o\s*n|From\s+the\s+Manufacturer)\b\s*:?\s*",
    re.I,
)

ABBR_LOOKBEHIND = (
    r"(?<!\bcu\.)(?<!\bft\.)(?<!\boz\.)(?<!\blbs\.)(?<!\bo\.e\.m\.)"
    r"(?<!\bno\.)(?<!\bapprox\.)(?<!\binc\.)(?<!\bvs\.)(?<!\bu\.s\.)"
)
SENT_SPLIT_RE = re.compile(ABBR_LOOKBEHIND + r"(?<=[.!?])\s+")

BOILERPLATE_PATTERNS: list[str] = [
    # Legal & trademark boilerplate
    r"all brand names and logos",
    r"all mentions of brand names",
    r"any warranties for this product",
    r"not affiliated with",
    r"use of them does not",
    r"any use of the (?:manufacturers|oem|\w+) brand",
    r"use of the manufacturers trade names",
    r"the oem brand names",
    r"denali pure brand",
    r"please note:\s*this is an? (?:upstart|generic)",
    r"please be aware that it is",
    r"registered trademarks",
    r"this is not an? .*oem product",
    r"not a .*oem product",
    r"independent of the original",
    r"these trademarks and part numbers are used only",
    # Warranty, shipping, customer service & promo spam
    (
        r"\b(?:warranty|guarantee|money back|satisfaction guaranteed|"
        r"customer service|contact us|click here|buy now)\b"
    ),
    r"we are committed to providing",
    r"fast,?\s*free shipping",
    r"send us a message",
    r"don'?t see your model number",
    r"this item is new!?",
    r"purchase with confidence",
    r"installation instructions (?:are not|do not)",
    r"music in the video by",
    r"designed & engineered by crucial air",
    r"this is a generic product",
    # Generic safety / manual advice
    r"wear work gloves",
    r"use genuine oem parts",
    r"refer to your (?:owners? )?manual",
    r"always take appropriate safety",
    # Generic filler
    r"^this product is (?:highly durable|easy to use|manufactured in|made in)\b",
    r"^easy to use and handle\.?$",
    r"^high quality product\.?$",
    r"^manufactured in (?:united states|china|usa)\.?$",
    # Company bios / PR blurbs
    r"this strengthens our position",
    r"we bring continued product line expansion",
    r"premier manufacturer,\s*distributor",
    r"has been producing industry-leading",
    r"provides state of the art",
    r"founded by a family",
    r"pioneers in design and innovation",
    r"we value for",
    r"produces both high-temperature and low-temperature",
    r"has been the rock solid refrigeration solution",
    r"approved by original equipment manufacturer",
    # Reseller status templates
    r"^this is an? (?:genuine|authorized|o\.e\.m|brand new climatek|upstart)",
    r"the model number and name for",
    r"it has a oem part",
    r"oem factory part",
    r"genuine original equipment manufacturer \(oem\) parts",
    r"^authorized part",
    r"^oem part (?:#|number)",
    r"fits (?:with )?various \w+ (?:brand )?models",
    r"authorized aftermarket product",
    r"genuine oem replacement part\.?$",
    r"^compatible with the following \w+ brands",
]
BOILERPLATE_RE = [re.compile(p, re.I) for p in BOILERPLATE_PATTERNS]
FEAT_DROP_RE = BOILERPLATE_RE[:24]

GENERIC_FEAT_RE = re.compile(
    r"^(?:easy to use(?: and handle)?|high quality product|"
    r"manufactured in .+|made in .+|brand new|100% brand new|"
    r"this is an original part!?|highly durable)\.?$",
    re.I,
)

WHOLE_DESC_TEMPLATE_RE = re.compile(
    r"(?:replaces\s+[\w\-]+(?:\s+[\w\-]+){3,}.*compatible with)"
    r"|(?:is a genuine oem \(original equipment manufacturer\) replacement part)"
    r"|(?:genuine oem replacement part\.\s+approved by original equipment)"
    r"|(?:\bis not a \w+ oem product\b)",
    re.I,
)

RESELLER_TEMPLATE_BRANDS = {
    "foreverpro",
    "prtst",
    "upstart components",
    "denali pure",
    "climatek",
}


def normalize_text(value: Any) -> str:
    """Normalize Unicode, unescape HTML, and strip tags, URLs, emojis, and extra whitespace."""
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", html.unescape(str(value)))
    text = TAG_RE.sub(" ", text)
    text = URL_RE.sub("", text)
    text = EMOJI_RE.sub(" ", text)
    text = DECOR_RE.sub(" ", text)
    return WS_RE.sub(" ", text).strip()


def squash_alnum(text: str) -> str:
    """Lowercase and keep only ASCII alphanumeric characters for fuzzy matching."""
    return re.sub(r"[^a-z0-9]", "", text.lower())


def clean_features(raw_features: Any, max_bullets: int = 6, max_words: int = 45) -> list[str]:
    """Normalize, deduplicate, and strip noisy/boilerplate feature bullets."""
    if raw_features is None or isinstance(raw_features, str):
        return []
    cleaned: list[str] = []
    seen: set[str] = set()
    for item in raw_features:
        text = normalize_text(item)
        if len(text) < 5 or text.endswith(":"):
            continue
        key = text.rstrip(".!?").lower()
        if key in seen:
            continue
        if GENERIC_FEAT_RE.match(text) or any(p.search(text) for p in FEAT_DROP_RE):
            continue
        seen.add(key)
        cleaned.append(" ".join(text.split()[:max_words]))
        if len(cleaned) >= max_bullets:
            break
    return cleaned


def clean_description(raw_description: Any) -> str:
    """Clean and chunk/sentence-deduplicate a raw description list or string."""
    if raw_description is None:
        return ""
    if isinstance(raw_description, str):
        chunks = [raw_description]
    else:
        try:
            chunks = [str(item) for item in raw_description if item is not None]
        except TypeError:
            chunks = [str(raw_description)]

    seen: set[str] = set()
    kept: list[str] = []
    for chunk in chunks:
        text = normalize_text(chunk)
        if not text:
            continue
        text = LEAD_HEAD_RE.sub("", text).strip()
        text = INLINE_HEAD_RE.sub("", text).strip()
        if not text:
            continue
        chunk_key = squash_alnum(text)
        if not chunk_key or chunk_key in seen:
            continue
        for sent in SENT_SPLIT_RE.split(text):
            sent = sent.strip()
            if not sent:
                continue
            dedupe_key = sent.rstrip(".!? ").lower()
            if not dedupe_key or dedupe_key in seen:
                continue
            seen.add(dedupe_key)
            if any(p.search(sent) for p in BOILERPLATE_RE):
                continue
            kept.append(sent)
        seen.add(chunk_key)
    return " ".join(kept).strip()
