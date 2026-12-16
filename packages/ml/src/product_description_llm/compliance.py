"""Marketplace policy, restricted-word, and generic AI fluff linter."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

Severity = Literal["blocker", "warning"]


@dataclass(frozen=True)
class PolicyViolation:
    """Single detected compliance or quality issue in listing text."""

    category: str
    severity: Severity
    phrase: str
    start: int
    end: int
    reason: str


@dataclass(frozen=True)
class ComplianceReport:
    """Aggregate marketplace compliance audit result."""

    passed: bool
    violations: list[PolicyViolation]


_RULES: list[tuple[str, Severity, re.Pattern[str], str]] = [
    (
        "Absolute / Safety Claim",
        "blocker",
        re.compile(
            r"\b(?:100%\s*safe|chemical[- ]free|non[- ]toxic|fda approved|clinically proven)\b",
            re.I,
        ),
        "Unsubstantiated safety/regulatory claims frequently trigger Amazon search suppression.",
    ),
    (
        "Warranty / Guarantee Claim",
        "blocker",
        re.compile(
            r"\b(?:lifetime warranty|money[- ]back guarantee|"
            r"100%\s*guaranteed|satisfaction guaranteed)\b",
            re.I,
        ),
        "Promotional warranty/guarantee claims risk detail-page suppression if unsupported.",
    ),
    (
        "Promotional / Ranking Spam",
        "blocker",
        re.compile(
            r"\b(?:best seller|#1 seller|top rated|cheap(?:est)?|on sale|buy now|"
            r"limited time|fast,?\s*free shipping|free shipping)\b",
            re.I,
        ),
        (
            "Time-sensitive, pricing, or promotional copy is prohibited "
            "in marketplace product descriptions."
        ),
    ),
    (
        "Off-Platform Contact / Markup",
        "blocker",
        re.compile(
            r"(?:https?://\S+|www\.\S+|<[^>]+>|"
            r"\b(?:send us a message|contact us|email us)\b)",
            re.I,
        ),
        "External URLs, raw HTML tags, and off-platform contact prompts violate listing policies.",
    ),
    (
        "Generic AI Fluff",
        "warning",
        re.compile(
            r"\b(?:elevate your|perfect for everyday use|high quality product|"
            r"engineered for reliable performance|seamless,?\s*hassle[- ]free)\b",
            re.I,
        ),
        "Generic marketing filler dilutes factual attribute indexing (e.g., Rufus / COSMO).",
    ),
]


def audit_marketplace_compliance(text: str) -> ComplianceReport:
    """Scan listing text for restricted claims, promotional spam, markup, and AI fluff."""
    violations: list[PolicyViolation] = []
    if not text:
        return ComplianceReport(passed=True, violations=violations)

    for category, severity, pattern, reason in _RULES:
        for match in pattern.finditer(text):
            violations.append(
                PolicyViolation(
                    category=category,
                    severity=severity,
                    phrase=match.group(0),
                    start=match.start(),
                    end=match.end(),
                    reason=reason,
                )
            )

    violations.sort(key=lambda v: v.start)
    has_blocker = any(v.severity == "blocker" for v in violations)
    return ComplianceReport(passed=not has_blocker, violations=violations)
