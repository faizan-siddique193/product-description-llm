"""FastAPI server exposing Gatekeeper generation, listing audit, batch CSV, and React SPA."""

from __future__ import annotations

import csv
import io
import json
import os
import re
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from backend.engine import DescriptionEngine
from backend.presets import PRESETS
from backend.schemas import (
    AuditRequest,
    GenerateRequest,
    GenerateResponse,
    HealthResponse,
    PresetProduct,
)

MAX_BATCH_ROWS = int(os.environ.get("MAX_BATCH_ROWS", "25"))
engine = DescriptionEngine()


@asynccontextmanager
async def lifespan(_: FastAPI):
    if os.environ.get("PRELOAD_MODEL", "false").lower() == "true":
        engine.ensure_loaded()
    yield


app = FastAPI(
    title="Qwen3 Marketplace Compliance & Description Gatekeeper API",
    version="1.1.0",
    description="Spec-locked product description generation, policy linting, and batch catalog audit.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Return service health and model load status."""
    return HealthResponse(
        status="ok",
        backend=engine.backend_mode,
        model_repo=engine.model_repo,
        model_loaded=engine.is_loaded,
    )


@app.get("/api/presets", response_model=list[PresetProduct])
def get_presets() -> list[PresetProduct]:
    """Return curated sample appliance products for quick evaluation."""
    return PRESETS


@app.post("/api/generate", response_model=GenerateResponse)
def generate_description(req: GenerateRequest) -> GenerateResponse:
    """Generate a spec-locked product description with auto-repair and compliance audit."""
    if not any(f.strip() for f in req.features):
        raise HTTPException(status_code=422, detail="At least one non-empty feature bullet is required.")
    text, prompt_used, metrics = engine.generate(req)
    return GenerateResponse(
        description=text,
        prompt_used=prompt_used,
        backend=engine.backend_mode,
        metrics=metrics,
    )


@app.post("/api/audit", response_model=GenerateResponse)
def audit_listing(req: AuditRequest) -> GenerateResponse:
    """Audit an existing product description against structured attributes and policy rules."""
    if not any(f.strip() for f in req.features):
        raise HTTPException(status_code=422, detail="At least one non-empty feature bullet is required.")
    prompt_used, metrics = engine.audit_existing(req, req.description)
    return GenerateResponse(
        description=req.description,
        prompt_used=prompt_used,
        backend=engine.backend_mode,
        metrics=metrics,
    )


@app.post("/api/generate/stream")
def stream_description(req: GenerateRequest) -> StreamingResponse:
    """Stream generated tokens via Server-Sent Events followed by Gatekeeper audit metrics."""
    if not any(f.strip() for f in req.features):
        raise HTTPException(status_code=422, detail="At least one non-empty feature bullet is required.")

    def event_stream():
        for event in engine.stream(req):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


def _parse_csv_features(raw: str) -> list[str]:
    parts = [p.strip() for p in re.split(r"[|\n;]+", raw or "") if p.strip()]
    return parts[:10]


@app.post("/api/batch/stream")
async def batch_audit_csv(file: UploadFile = File(...)) -> StreamingResponse:
    """Upload a supplier CSV and stream per-SKU audit/generation progress via SSE."""
    raw_bytes = await file.read()
    try:
        text = raw_bytes.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="CSV file must be UTF-8 encoded.") from exc

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(status_code=400, detail="CSV file has no header row.")

    norm_fields = {f.strip().lower(): f for f in reader.fieldnames}
    if "title" not in norm_fields or "features" not in norm_fields:
        raise HTTPException(
            status_code=422,
            detail="CSV must contain at least 'title' and 'features' columns.",
        )

    rows = list(reader)
    if not rows:
        raise HTTPException(status_code=400, detail="CSV contains no data rows.")
    if len(rows) > MAX_BATCH_ROWS:
        raise HTTPException(
            status_code=422,
            detail=f"Batch size {len(rows)} exceeds limit of {MAX_BATCH_ROWS} rows per upload.",
        )

    def get_col(row: dict[str, str], name: str) -> str:
        orig = norm_fields.get(name)
        return (row.get(orig) or "").strip() if orig else ""

    def event_stream():
        total = len(rows)
        yield f"data: {json.dumps({'type': 'start', 'total': total})}\n\n"
        verified_count = 0
        repaired_count = 0

        for idx, raw_row in enumerate(rows):
            feats = _parse_csv_features(get_col(raw_row, "features"))
            title = get_col(raw_row, "title")
            if len(title) < 3 or not feats:
                continue
            req = GenerateRequest(
                title=title,
                features=feats,
                brand=get_col(raw_row, "brand"),
                product_type=get_col(raw_row, "product_type"),
                part_number=get_col(raw_row, "part_number"),
                model_number=get_col(raw_row, "model_number"),
                material=get_col(raw_row, "material"),
                color=get_col(raw_row, "color"),
                specs_text=get_col(raw_row, "specs_text"),
                temperature=0.0,
            )
            result = engine.process_batch_row(idx, req, get_col(raw_row, "description"))
            if result.metrics.verdict == "VERIFIED_SAFE":
                verified_count += 1
            if result.metrics.repair_applied or result.source_action == "repaired_existing":
                repaired_count += 1
            yield f"data: {json.dumps({'type': 'row', 'index': idx + 1, 'total': total, 'result': result.model_dump()}, ensure_ascii=False)}\n\n"

        yield f"data: {json.dumps({'type': 'done', 'total': total, 'verified': verified_count, 'repaired': repaired_count})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str) -> FileResponse:
        candidate = FRONTEND_DIST / full_path
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(FRONTEND_DIST / "index.html")
