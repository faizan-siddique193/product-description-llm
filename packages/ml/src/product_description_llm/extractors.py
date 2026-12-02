"""Structured attribute, brand, category, and specification extraction."""

from __future__ import annotations

import json
from typing import Any

from product_description_llm.cleaning import normalize_text

BRAND_ALIASES = {
    "ge": "GE",
    "general electric": "GE",
    "ge appliances": "GE",
    "samsung": "Samsung",
    "lg": "LG",
    "lg electronics": "LG",
    "whirlpool": "Whirlpool",
    "frigidaire": "Frigidaire",
    "bosch": "Bosch",
    "maytag": "Maytag",
    "kitchenaid": "KitchenAid",
    "electrolux": "Electrolux",
    "kenmore": "Kenmore",
    "supco": "Supco",
    "broan": "Broan",
    "broan-nutone": "Broan-NuTone",
    "norcold inc": "Norcold",
    "norcold": "Norcold",
}

GENERIC_CATEGORIES = {
    "",
    "Parts & Accessories",
    "Replacement Parts",
    "Accessories",
}

# Only specs from `details` that genuinely affect product descriptions
SPEC_FIELD_MAP: list[tuple[str, tuple[str, ...]]] = [
    ("dimensions", ("Product Dimensions", "Item Dimensions LxWxH", "Size")),
    ("capacity", ("Capacity",)),
    ("wattage", ("Wattage",)),
    ("voltage", ("Voltage",)),
    ("weight", ("Item Weight",)),
    ("quantity", ("Item Package Quantity", "Number of Pieces", "Number of Items")),
    ("installation_type", ("Installation Type",)),
    ("power_source", ("Power Source", "Fuel type")),
    ("included_components", ("Included Components",)),
    ("special_features", ("Special Features", "Special Feature")),
    ("compatible_devices", ("Compatible Devices",)),
]

INVALID_VALUES = {"", "none", "null", "nan", "unknown", "n/a"}


def canonical_brand(raw_brand: str) -> str:
    """Normalize brand capitalization and collapse known manufacturer aliases."""
    brand = normalize_text(raw_brand)
    if not brand:
        return ""
    return BRAND_ALIASES.get(brand.lower(), brand)


def extract_leaf_category(categories: Any) -> str:
    """Return the most specific non-generic category name from the category path."""
    if categories is None or isinstance(categories, str):
        return ""
    items = [normalize_text(c) for c in categories if c is not None and normalize_text(c)]
    if not items or items[-1] in GENERIC_CATEGORIES:
        return ""
    return items[-1]


def parse_details(raw_details: Any) -> dict[str, Any]:
    """Safely parse the JSON-encoded `details` field into a dictionary."""
    if not raw_details:
        return {}
    if isinstance(raw_details, dict):
        return raw_details
    try:
        parsed = json.loads(raw_details)
        return parsed if isinstance(parsed, dict) else {}
    except Exception:
        return {}


def extract_product_fields(details: dict[str, Any], store: Any) -> dict[str, Any]:
    """Extract canonicalized attributes and description-relevant technical specs."""

    def first_valid(*keys: str) -> str:
        for key in keys:
            if key in details and not isinstance(details[key], dict):
                val = normalize_text(details[key]).strip(" ,")
                if val.lower() not in INVALID_VALUES:
                    return val
        return ""

    raw_brand = first_valid("Brand", "Brand Name", "Manufacturer") or normalize_text(store)
    brand = canonical_brand(raw_brand)
    part_number = first_valid("Part Number")
    if not (any(ch.isdigit() for ch in part_number) and len(part_number) <= 30):
        part_number = ""

    model_number = first_valid("Item model number", "Model Name", "Model Info")
    if model_number == part_number or len(model_number) > 35:
        model_number = ""

    specs: dict[str, str] = {}
    for out_key, source_keys in SPEC_FIELD_MAP:
        val = first_valid(*source_keys)
        if val and len(val) <= 120:
            specs[out_key] = val

    return {
        "brand": brand,
        "part_number": part_number,
        "model_number": model_number,
        "material": first_valid("Material", "Material Type"),
        "color": first_valid("Color", "Finish Type", "Finish"),
        "specs": specs,
    }


def format_specs_text(specs: dict[str, str]) -> str:
    """Render structured specs dictionary as readable key-value text."""
    return "; ".join(f"{k.replace('_', ' ')}: {v}" for k, v in specs.items() if v)
