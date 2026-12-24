import hashlib
import hmac
import json
import os
import re
import time
from base64 import urlsafe_b64decode, urlsafe_b64encode

import httpx
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

app = FastAPI()
SPACE = "https://engfaizan-groundwork-inference.hf.space/gradio_api/call"
PRODUCTS = {
    "filter": {
        "title": "Refrigerator water filter", "brand": "Northline",
        "part_number": "WF-007B", "model_number": "RF-410",
        "features": ["200-gallon capacity", "Fits model RF-410"],
    },
    "rack": {
        "title": "Stainless steel oven rack", "brand": "Aster", "material": "Stainless steel",
        "part_number": "OR-123", "model_number": "OV-200",
        "features": ["18-inch width", "Fits model OV-200"],
    },
}
SAVED = {
    "filter": (
        "Northline Refrigerator Water Filter WF-007B is a 200-gallon capacity filter "
        "that fits model RF-410."
    ),
    "rack": "This stainless steel oven rack is 18 inches wide and fits model OV-200.",
}


class DraftRequest(BaseModel):
    sample: str = Field(max_length=16)
    saved: bool = False


class ApprovalRequest(BaseModel):
    token: str = Field(max_length=4096)


def check_access(provided):
    secret = os.environ.get("GROUNDWORK_SECRET")
    if not secret or not provided or not hmac.compare_digest(secret, provided):
        raise HTTPException(403, "Access denied")
    return secret.encode()


def contains_part(text, part):
    return re.search(rf"(?<![\w/-]){re.escape(part)}(?![\w/-])", text) is not None


def signature(payload, secret):
    return hmac.new(secret, payload.encode(), hashlib.sha256).hexdigest()


def sign_draft(sample, draft, secret):
    encoded = json.dumps([sample, draft, int(time.time()) + 900]).encode()
    payload = urlsafe_b64encode(encoded).decode()
    return payload + "." + signature(payload, secret)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/samples")
def samples():
    return PRODUCTS


@app.post("/generate")
async def generate(request: DraftRequest, x_groundwork_key: str | None = Header(default=None)):
    secret = check_access(x_groundwork_key)
    product = PRODUCTS.get(request.sample)
    if product is None:
        raise HTTPException(404, "Unknown sample")
    draft = SAVED[request.sample]
    source = "saved"
    if not request.saved:
        try:
            async with httpx.AsyncClient(timeout=20) as client:
                reply = await client.post(SPACE + "/v2/generate_batch", json={
                    "items_json": json.dumps([product]), "max_new_tokens": 160, "temperature": 0,
                })
                reply.raise_for_status()
                event_id = reply.json()["event_id"]
                result = await client.get(SPACE + "/generate_batch/" + event_id)
                result.raise_for_status()
                match = re.search(r"^event: complete\r?\ndata: (.+)$", result.text, re.M)
                if match:
                    [draft] = json.loads(json.loads(match[1])[0])
                    if not isinstance(draft, str) or not draft.strip() or len(draft) > 1600:
                        raise ValueError("Unexpected draft")
                    source = "live"
                else:
                    source = "quota" if "ZeroGPU quota exceeded" in result.text else "unavailable"
        except (httpx.HTTPError, KeyError, TypeError, ValueError):
            draft = SAVED[request.sample]
            source = "unavailable"
    part = product["part_number"]
    return {
        "draft": draft, "source": source, "part": part, "passed": contains_part(draft, part),
        "token": sign_draft(request.sample, draft, secret),
    }


@app.post("/approve")
def approve(request: ApprovalRequest, x_groundwork_key: str | None = Header(default=None)):
    secret = check_access(x_groundwork_key)
    try:
        payload, supplied = request.token.split(".", 1)
        if not hmac.compare_digest(signature(payload, secret), supplied):
            raise ValueError("Invalid signature")
        sample, draft, expires = json.loads(urlsafe_b64decode(payload))
        if expires < time.time():
            raise ValueError("Expired draft")
    except (ValueError, TypeError):
        raise HTTPException(400, "Invalid or expired draft") from None
    if not contains_part(draft, PRODUCTS[sample]["part_number"]):
        raise HTTPException(422, "Expected part number is missing or changed")
    return {"approved": True}
