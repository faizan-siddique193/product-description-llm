"""FastAPI server exposing product description generation, SSE streaming, and React UI."""

from __future__ import annotations

import json
import os
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from backend.engine import DescriptionEngine
from backend.presets import PRESETS
from backend.schemas import GenerateRequest, GenerateResponse, HealthResponse, PresetProduct

engine = DescriptionEngine()


@asynccontextmanager
async def lifespan(_: FastAPI):
    if os.environ.get("PRELOAD_MODEL", "false").lower() == "true":
        engine.ensure_loaded()
    yield


app = FastAPI(
    title="Qwen3 Product Description Studio API",
    version="1.0.0",
    description="Grounded product description generation powered by fine-tuned Qwen3-4B QLoRA.",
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
    """Generate a grounded product description and return quality metrics."""
    if not any(f.strip() for f in req.features):
        raise HTTPException(status_code=422, detail="At least one non-empty feature bullet is required.")
    text, prompt_used, metrics = engine.generate(req)
    return GenerateResponse(
        description=text,
        prompt_used=prompt_used,
        backend=engine.backend_mode,
        metrics=metrics,
    )


@app.post("/api/generate/stream")
def stream_description(req: GenerateRequest) -> StreamingResponse:
    """Stream generated tokens via Server-Sent Events followed by grounding metrics."""
    if not any(f.strip() for f in req.features):
        raise HTTPException(status_code=422, detail="At least one non-empty feature bullet is required.")

    def event_stream():
        for event in engine.stream(req):
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"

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
