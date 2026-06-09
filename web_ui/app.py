"""FastAPI backend for the Stage 5 workflow web interface."""

from __future__ import annotations

import asyncio
import os
from pathlib import Path
from time import perf_counter
from uuid import uuid4

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from common.a2a_client import delegate
from common.registry_client import discover

load_dotenv()

STATIC_DIR = Path(__file__).parent / "static"
REGISTRY_URL = os.getenv("REGISTRY_URL", "http://localhost:10000")

SERVICES = [
    {"id": "registry", "name": "Registry", "url": REGISTRY_URL, "health": "/health"},
    {"id": "customer", "name": "Customer Agent", "url": "http://localhost:10100", "health": "/.well-known/agent.json"},
    {"id": "law", "name": "Law Agent", "url": "http://localhost:10101", "health": "/.well-known/agent.json"},
    {"id": "tax", "name": "Tax Agent", "url": "http://localhost:10102", "health": "/.well-known/agent.json"},
    {"id": "compliance", "name": "Compliance Agent", "url": "http://localhost:10103", "health": "/.well-known/agent.json"},
]

app = FastAPI(title="Stage 5 Workflow UI", version="1.0.0")


class QueryRequest(BaseModel):
    question: str = Field(min_length=5, max_length=2000)


class QueryResponse(BaseModel):
    answer: str
    latency_seconds: float
    trace_id: str
    routing_mode: str
    model: str


async def _service_status(client: httpx.AsyncClient, service: dict[str, str]) -> dict:
    try:
        response = await client.get(f"{service['url']}{service['health']}")
        response.raise_for_status()
        return {**service, "status": "online"}
    except Exception:
        return {**service, "status": "offline"}


@app.get("/")
async def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/v1/system/status")
async def system_status() -> dict:
    async with httpx.AsyncClient(timeout=3.0) as client:
        statuses = await asyncio.gather(
            *(_service_status(client, service) for service in SERVICES)
        )
    return {
        "data": {
            "services": statuses,
            "routing_mode": os.getenv("LAW_ROUTING_MODE", "llm"),
            "model": os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite"),
        }
    }


@app.post("/api/v1/queries", response_model=QueryResponse)
async def run_query(payload: QueryRequest) -> QueryResponse:
    trace_id = str(uuid4())
    context_id = str(uuid4())
    started_at = perf_counter()

    try:
        endpoint = await discover("legal_question")
        answer = await delegate(
            endpoint="http://localhost:10100",
            question=payload.question.strip(),
            context_id=context_id,
            trace_id=trace_id,
            depth=0,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail="Stage 5 services are unavailable or failed to process the request.",
        ) from exc

    if not endpoint or not answer:
        raise HTTPException(status_code=502, detail="Stage 5 returned an empty response.")

    return QueryResponse(
        answer=answer,
        latency_seconds=round(perf_counter() - started_at, 2),
        trace_id=trace_id,
        routing_mode=os.getenv("LAW_ROUTING_MODE", "llm"),
        model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite"),
    )
