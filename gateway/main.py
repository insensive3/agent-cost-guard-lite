"""Agent Cost Guard Lite (MIT) — Lightweight OpenAI-Compatible 3-Tier Cost Router."""

from __future__ import annotations

import hmac
import logging
import os
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
import yaml
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

from gateway.ledger import TokenLedger
from gateway.router import select_route

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("gateway.lite")

CONFIG_PATH = Path(os.getenv("PRICING_CONFIG_PATH", "config/pricing.yaml"))
LEDGER_DB_PATH = os.getenv("LEDGER_DB_PATH", "data/ledger.db")
MOCK_UPSTREAM = os.getenv("MOCK_UPSTREAM", "false").lower() == "true"
GATEWAY_API_KEY = os.getenv("GATEWAY_API_KEY", "")

ledger = TokenLedger(db_path=LEDGER_DB_PATH)
_http_client: Optional[httpx.AsyncClient] = None


def load_config() -> Dict[str, Any]:
    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global _http_client
    _http_client = httpx.AsyncClient(timeout=60.0)
    yield
    if _http_client is not None:
        await _http_client.aclose()
        _http_client = None


app = FastAPI(title="Agent Cost Guard Lite (MIT)", version="2.1.0-lite", lifespan=lifespan)


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatCompletionRequest(BaseModel):
    model: Optional[str] = Field(default="auto", description="Use 'auto' for 3-tier complexity routing")
    messages: List[ChatMessage]
    temperature: Optional[float] = 0.2
    max_tokens: Optional[int] = None


def _verify_auth(authorization: Optional[str]) -> None:
    if not GATEWAY_API_KEY:
        return
    expected = f"Bearer {GATEWAY_API_KEY}"
    if not authorization or not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing Gateway API key")


async def _call_upstream(
    model_name: str,
    model_cfg: Dict[str, Any],
    payload: Dict[str, Any],
) -> Dict[str, Any]:
    if MOCK_UPSTREAM:
        prompt_chars = sum(len(m.get("content", "")) for m in payload["messages"])
        prompt_tokens = max(prompt_chars // 4, 12)
        cached_tokens = int(prompt_tokens * 0.4)
        completion_tokens = 48
        return {
            "id": f"chatcmpl-lite-{uuid.uuid4().hex[:10]}",
            "object": "chat.completion",
            "model": model_name,
            "choices": [
                {
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": f"[MOCK:{model_name}] Routed successfully by Agent Cost Guard Lite.",
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": prompt_tokens,
                "completion_tokens": completion_tokens,
                "total_tokens": prompt_tokens + completion_tokens,
                "prompt_tokens_details": {"cached_tokens": cached_tokens},
            },
        }

    api_key = os.getenv(model_cfg["api_key_env"], "")
    if not api_key:
        raise RuntimeError(f"Missing environment variable {model_cfg['api_key_env']} for model {model_name}")

    url = f"{model_cfg['base_url'].rstrip('/')}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    body = {**payload, "model": model_name}
    assert _http_client is not None
    resp = await _http_client.post(url, headers=headers, json=body)
    resp.raise_for_status()
    return resp.json()


@app.get("/health")
async def health() -> Dict[str, Any]:
    return {"status": "ok", "edition": "lite-mit", "version": "2.1.0-lite", "mock_upstream": MOCK_UPSTREAM}


@app.get("/v1/stats")
async def stats(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
    _verify_auth(authorization)
    return ledger.get_summary()


@app.post("/v1/chat/completions")
async def chat_completions(
    req: ChatCompletionRequest,
    authorization: Optional[str] = Header(default=None),
    x_task_id: Optional[str] = Header(default=None),
) -> Dict[str, Any]:
    _verify_auth(authorization)
    config = load_config()
    task_id = x_task_id or f"task-{uuid.uuid4().hex[:8]}"
    messages_dicts = [m.model_dump() for m in req.messages]
    models_cfg = config.get("models", {})

    decision = select_route(messages_dicts, req.model, config)
    chosen_model = decision.model
    payload = req.model_dump(exclude_none=True)
    start = time.perf_counter()

    try:
        upstream_resp = await _call_upstream(chosen_model, models_cfg[chosen_model], payload)
    except Exception as primary_err:
        if decision.fallback_model and decision.fallback_model in models_cfg:
            logger.warning("Primary %s failed (%s); falling back to %s", chosen_model, primary_err, decision.fallback_model)
            chosen_model = decision.fallback_model
            upstream_resp = await _call_upstream(chosen_model, models_cfg[chosen_model], payload)
        else:
            raise HTTPException(status_code=502, detail=f"Upstream call failed: {primary_err}") from primary_err

    latency_ms = int((time.perf_counter() - start) * 1000)
    usage = upstream_resp.get("usage", {})
    prompt_tokens = int(usage.get("prompt_tokens", 0))
    completion_tokens = int(usage.get("completion_tokens", 0))
    cached_tokens = int(usage.get("prompt_tokens_details", {}).get("cached_tokens", 0))

    cost_usd = ledger.compute_cost_usd(
        models_cfg[chosen_model],
        prompt_tokens=prompt_tokens,
        cached_tokens=cached_tokens,
        completion_tokens=completion_tokens,
    )

    ledger.record(
        task_id=task_id,
        tier=decision.tier,
        model=chosen_model,
        prompt_tokens=prompt_tokens,
        cached_tokens=cached_tokens,
        completion_tokens=completion_tokens,
        cost_usd=cost_usd,
        latency_ms=latency_ms,
    )

    upstream_resp["gateway_meta"] = {
        "edition": "lite-mit",
        "task_id": task_id,
        "tier": decision.tier,
        "routed_model": chosen_model,
        "route_reason": decision.reason,
        "cost_usd": cost_usd,
        "latency_ms": latency_ms,
    }
    return upstream_resp
