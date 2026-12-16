"""Pydantic request and response schemas for the Product Description Gatekeeper API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class GenerateRequest(BaseModel):
    """Structured product attributes and decoding options."""

    title: str = Field(..., min_length=3, max_length=300)
    features: list[str] = Field(..., min_length=1, max_length=10)
    brand: str = Field(default="", max_length=100)
    product_type: str = Field(default="", max_length=120)
    part_number: str = Field(default="", max_length=60)
    model_number: str = Field(default="", max_length=60)
    material: str = Field(default="", max_length=80)
    color: str = Field(default="", max_length=80)
    specs_text: str = Field(default="", max_length=500)
    temperature: float = Field(default=0.0, ge=0.0, le=1.0)
    max_tokens: int = Field(default=200, ge=40, le=350)


class AuditRequest(GenerateRequest):
    """Audit an existing product description against structured ground-truth attributes."""

    description: str = Field(..., min_length=1, max_length=3000)


class PolicyViolationSchema(BaseModel):
    """Single detected marketplace compliance or AI fluff violation."""

    category: str
    severity: Literal["blocker", "warning"]
    phrase: str
    start: int
    end: int
    reason: str


class GroundingMetrics(BaseModel):
    """Real-time grounding, compliance, attribute coverage, and repair audit."""

    n_words: int
    word_ground: float
    num_ground: float
    copy_ratio: float
    grounding_passed: bool
    compliance_passed: bool
    violations: list[PolicyViolationSchema] = Field(default_factory=list)
    material_issues: list[str] = Field(default_factory=list)
    claim_issues: list[str] = Field(default_factory=list)
    attribute_coverage: dict[str, bool] = Field(default_factory=dict)
    coverage_ratio: float = 1.0
    repair_applied: bool = False
    repaired_issues: list[str] = Field(default_factory=list)
    verdict: Literal["VERIFIED_SAFE", "NEEDS_REVIEW"]
    latency_ms: float


class GenerateResponse(BaseModel):
    """Completed product description response with full gatekeeper audit."""

    description: str
    prompt_used: str
    backend: str
    metrics: GroundingMetrics


class PresetProduct(BaseModel):
    """Sample product preset for one-click UI testing."""

    id: str
    label: str
    payload: GenerateRequest


class HealthResponse(BaseModel):
    """Service health and active model backend status."""

    status: str
    backend: str
    model_repo: str
    model_loaded: bool


class BatchRowResult(BaseModel):
    """Result for one SKU row processed in a batch CSV audit."""

    row_index: int
    title: str
    brand: str
    part_number: str
    source_action: Literal["audited_existing", "generated", "repaired_existing"]
    description: str
    metrics: GroundingMetrics
