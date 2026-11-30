"""Pydantic request and response schemas for the Product Description API."""

from __future__ import annotations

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


class GroundingMetrics(BaseModel):
    """Real-time factual grounding and copy metrics for a generated description."""

    n_words: int
    word_ground: float
    num_ground: float
    copy_ratio: float
    grounding_passed: bool
    latency_ms: float


class GenerateResponse(BaseModel):
    """Completed product description response with grounding audit."""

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
