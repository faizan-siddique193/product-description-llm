"""Inference engine with GGUF/mock generation, Gatekeeper auditing, and auto-repair."""

from __future__ import annotations

import os
import threading
import time
from collections.abc import Iterator
from typing import Any

import pandas as pd
from huggingface_hub import hf_hub_download

from backend.schemas import (
    BatchRowResult,
    GenerateRequest,
    GroundingMetrics,
    PolicyViolationSchema,
)
from product_description_llm.compliance import audit_marketplace_compliance
from product_description_llm.config import SYSTEM_PROMPT
from product_description_llm.formatting import format_user_prompt
from product_description_llm.scoring import (
    check_material_and_claim_consistency,
    compute_attribute_coverage,
    compute_grounding_metrics,
    find_ungrounded_numbers,
)

DEFAULT_GGUF_REPO = os.environ.get("GGUF_REPO_ID", "EngFaizan/qwen3-4b-amazon-appliances-gguf")
DEFAULT_GGUF_FILE = os.environ.get("GGUF_FILENAME", "qwen3-4b-appliances-q4_k_m.gguf")


def build_row_dict(req: GenerateRequest) -> dict[str, Any]:
    """Convert API request into the schema expected by formatting & grounding helpers."""
    return {
        "title": req.title.strip(),
        "brand": req.brand.strip(),
        "product_type": req.product_type.strip(),
        "part_number": req.part_number.strip(),
        "model_number": req.model_number.strip(),
        "material": req.material.strip(),
        "color": req.color.strip(),
        "specs_text": req.specs_text.strip(),
        "features": [f.strip() for f in req.features if f.strip()],
    }


def score_output(
    req: GenerateRequest,
    description: str,
    latency_ms: float,
    repair_applied: bool = False,
    repaired_issues: list[str] | None = None,
) -> GroundingMetrics:
    """Run full Gatekeeper audit: grounding, policy compliance, material/claims, and coverage."""
    row = build_row_dict(req)
    scored = compute_grounding_metrics(
        pd.Series(
            {
                **row,
                "description": description,
                "specs": {"specs": row["specs_text"]},
            }
        )
    )
    num_ground = float(scored["num_ground"])
    word_ground = float(scored["word_ground"])
    grounding_passed = num_ground >= 0.85 and word_ground >= 0.36

    compliance = audit_marketplace_compliance(description)
    consistency = check_material_and_claim_consistency(row, description)
    coverage, coverage_ratio = compute_attribute_coverage(row, description)

    violations = [
        PolicyViolationSchema(
            category=v.category,
            severity=v.severity,
            phrase=v.phrase,
            start=v.start,
            end=v.end,
            reason=v.reason,
        )
        for v in compliance.violations
    ]

    verdict_ok = (
        grounding_passed
        and compliance.passed
        and not consistency["material_issues"]
        and not consistency["claim_issues"]
    )

    return GroundingMetrics(
        n_words=int(scored["n_words"]),
        word_ground=round(word_ground, 4),
        num_ground=round(num_ground, 4),
        copy_ratio=round(float(scored["copy_ratio"]), 4),
        grounding_passed=grounding_passed,
        compliance_passed=compliance.passed,
        violations=violations,
        material_issues=consistency["material_issues"],
        claim_issues=consistency["claim_issues"],
        attribute_coverage=coverage,
        coverage_ratio=coverage_ratio,
        repair_applied=repair_applied,
        repaired_issues=repaired_issues or [],
        verdict="VERIFIED_SAFE" if verdict_ok else "NEEDS_REVIEW",
        latency_ms=round(latency_ms, 1),
    )


def _collect_repair_reasons(req: GenerateRequest, description: str, metrics: GroundingMetrics) -> list[str]:
    """Identify concrete grounding or policy issues that warrant an auto-repair pass."""
    reasons: list[str] = []
    if metrics.num_ground < 1.0:
        bad_nums = find_ungrounded_numbers(build_row_dict(req), description)
        if bad_nums:
            reasons.append(f"Ungrounded numbers/codes: {', '.join(bad_nums[:5])}")
        else:
            reasons.append("Ungrounded numerical claim")
    reasons.extend(metrics.material_issues)
    reasons.extend(metrics.claim_issues)
    for v in metrics.violations:
        if v.severity == "blocker":
            reasons.append(f"Policy blocker '{v.phrase}' ({v.category})")
    return reasons


class DescriptionEngine:
    """Thread-safe wrapper around llama-cpp-python GGUF or mock backend with auto-repair."""

    def __init__(self) -> None:
        self.backend_mode = os.environ.get("LLM_BACKEND", "gguf").lower()
        self.model_repo = DEFAULT_GGUF_REPO
        self._llm: Any = None
        self._lock = threading.Lock()

    @property
    def is_loaded(self) -> bool:
        return self.backend_mode == "mock" or self._llm is not None

    def ensure_loaded(self) -> None:
        """Lazily download and initialize the GGUF model on CPU."""
        if self.backend_mode == "mock" or self._llm is not None:
            return
        with self._lock:
            if self._llm is not None:
                return
            from llama_cpp import Llama

            local_path = os.environ.get("GGUF_LOCAL_PATH")
            if local_path and os.path.exists(local_path):
                model_path = local_path
            else:
                model_path = hf_hub_download(
                    repo_id=self.model_repo,
                    filename=DEFAULT_GGUF_FILE,
                    token=os.environ.get("HF_TOKEN") or None,
                )

            n_threads = int(os.environ.get("LLAMA_N_THREADS", "2"))
            n_ctx = int(os.environ.get("LLAMA_N_CTX", "1536"))
            self._llm = Llama(
                model_path=model_path,
                n_ctx=n_ctx,
                n_threads=n_threads,
                verbose=False,
            )

    def _mock_generate(self, req: GenerateRequest) -> str:
        """Deterministic grounded synthesis used in CI and local UI dev without GGUF."""
        row = build_row_dict(req)
        parts = [f"{row['title']}."]
        for feat in row["features"][:4]:
            sentence = feat.rstrip(".")
            parts.append(f"{sentence}.")
        if row["material"] or row["color"]:
            attrs = " ".join(x for x in [row["color"], row["material"]] if x)
            parts.append(f"Constructed with {attrs}.")
        return " ".join(parts)

    def _run_llm(self, user_prompt: str, max_tokens: int, temperature: float) -> str:
        if self.backend_mode == "mock":
            raise RuntimeError("_run_llm should not be called in mock mode")
        self.ensure_loaded()
        with self._lock:
            resp = self._llm.create_chat_completion(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=max_tokens,
                temperature=temperature,
                top_p=0.9 if temperature > 0 else 1.0,
            )
        return resp["choices"][0]["message"]["content"].strip()

    def _repair_description(
        self,
        req: GenerateRequest,
        user_prompt: str,
        draft: str,
        issues: list[str],
    ) -> str:
        """Run a constrained zero-temperature repair pass to remove flagged issues."""
        if self.backend_mode == "mock":
            # Strip flagged phrases/sentences in mock mode and fall back to grounded synthesis
            cleaned = self._mock_generate(req)
            if audit_marketplace_compliance(cleaned).passed:
                return cleaned
            return f"{req.title.strip()}."

        repair_prompt = (
            f"{user_prompt}\n\n"
            f"Previous draft:\n{draft}\n\n"
            "Fix these compliance/grounding issues in a single clean rewrite without inventing any facts:\n"
            + "\n".join(f"- {issue}" for issue in issues)
        )
        return self._run_llm(repair_prompt, max_tokens=req.max_tokens, temperature=0.0)

    def _finalize_with_repair(
        self, req: GenerateRequest, user_prompt: str, draft: str, t0: float
    ) -> tuple[str, GroundingMetrics]:
        initial_metrics = score_output(req, draft, (time.perf_counter() - t0) * 1000.0)
        issues = _collect_repair_reasons(req, draft, initial_metrics)
        if not issues:
            return draft, initial_metrics

        repaired = self._repair_description(req, user_prompt, draft, issues)
        final_metrics = score_output(
            req,
            repaired,
            (time.perf_counter() - t0) * 1000.0,
            repair_applied=True,
            repaired_issues=issues,
        )
        return repaired, final_metrics

    def generate(self, req: GenerateRequest) -> tuple[str, str, GroundingMetrics]:
        """Generate a grounded description with automatic Gatekeeper repair if needed."""
        row = build_row_dict(req)
        user_prompt = format_user_prompt(row)
        t0 = time.perf_counter()

        if self.backend_mode == "mock":
            draft = self._mock_generate(req)
        else:
            draft = self._run_llm(user_prompt, max_tokens=req.max_tokens, temperature=req.temperature)

        final_text, metrics = self._finalize_with_repair(req, user_prompt, draft, t0)
        return final_text, user_prompt, metrics

    def audit_existing(self, req: GenerateRequest, description: str) -> tuple[str, GroundingMetrics]:
        """Audit an existing description without calling the LLM."""
        row = build_row_dict(req)
        user_prompt = format_user_prompt(row)
        t0 = time.perf_counter()
        metrics = score_output(req, description, (time.perf_counter() - t0) * 1000.0)
        return user_prompt, metrics

    def process_batch_row(
        self, row_index: int, req: GenerateRequest, existing_description: str = ""
    ) -> BatchRowResult:
        """Audit an existing description or generate/repair a compliant one for a batch SKU."""
        desc = existing_description.strip()
        if desc:
            t0 = time.perf_counter()
            existing_metrics = score_output(req, desc, (time.perf_counter() - t0) * 1000.0)
            if existing_metrics.verdict == "VERIFIED_SAFE":
                return BatchRowResult(
                    row_index=row_index,
                    title=req.title,
                    brand=req.brand,
                    part_number=req.part_number,
                    source_action="audited_existing",
                    description=desc,
                    metrics=existing_metrics,
                )
            repaired_text, _, repaired_metrics = self.generate(req)
            repaired_metrics.repair_applied = True
            repaired_metrics.repaired_issues = (
                _collect_repair_reasons(req, desc, existing_metrics) or repaired_metrics.repaired_issues
            )
            return BatchRowResult(
                row_index=row_index,
                title=req.title,
                brand=req.brand,
                part_number=req.part_number,
                source_action="repaired_existing",
                description=repaired_text,
                metrics=repaired_metrics,
            )

        gen_text, _, gen_metrics = self.generate(req)
        return BatchRowResult(
            row_index=row_index,
            title=req.title,
            brand=req.brand,
            part_number=req.part_number,
            source_action="generated",
            description=gen_text,
            metrics=gen_metrics,
        )

    def stream(self, req: GenerateRequest) -> Iterator[dict[str, Any]]:
        """Yield incremental token chunks followed by a Gatekeeper-audited done event."""
        row = build_row_dict(req)
        user_prompt = format_user_prompt(row)
        t0 = time.perf_counter()

        if self.backend_mode == "mock":
            draft = self._mock_generate(req)
            for word in draft.split(" "):
                yield {"type": "token", "content": word + " "}
                time.sleep(0.01)
            final_text, metrics = self._finalize_with_repair(req, user_prompt, draft, t0)
            yield {
                "type": "done",
                "description": final_text,
                "prompt_used": user_prompt,
                "backend": self.backend_mode,
                "metrics": metrics.model_dump(),
            }
            return

        self.ensure_loaded()
        chunks: list[str] = []
        with self._lock:
            stream_iter = self._llm.create_chat_completion(
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                max_tokens=req.max_tokens,
                temperature=req.temperature,
                top_p=0.9 if req.temperature > 0 else 1.0,
                stream=True,
            )
            for chunk in stream_iter:
                delta = chunk["choices"][0]["delta"].get("content")
                if delta:
                    chunks.append(delta)
                    yield {"type": "token", "content": delta}

        draft = "".join(chunks).strip()
        final_text, metrics = self._finalize_with_repair(req, user_prompt, draft, t0)
        yield {
            "type": "done",
            "description": final_text,
            "prompt_used": user_prompt,
            "backend": self.backend_mode,
            "metrics": metrics.model_dump(),
        }
