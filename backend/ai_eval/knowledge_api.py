"""Versioned offline knowledge evaluation endpoints."""

import hmac
import math
import re

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from ai_eval.knowledge import (
    KnowledgeCase,
    KnowledgeResult,
    KnowledgeRun,
    compare_knowledge,
    evaluate_knowledge,
    gate_knowledge,
)


def redact(text: str) -> str:
    text = re.sub(r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}", "[EMAIL]", text)
    return re.sub(r"(?i)\b(?:sk|key|token)-[A-Za-z0-9_-]{8,}\b", "[SECRET]", text)


def redact_value(value):
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        return [redact_value(item) for item in value]
    if isinstance(value, dict):
        return {key: redact_value(item) for key, item in value.items()}
    return value


def router(store, settings):
    api = APIRouter(prefix="/api/v1/knowledge", tags=["Knowledge evaluations"])

    def authorized(token: str | None):
        expected = settings.ingest_token.get_secret_value()
        if not expected:
            raise HTTPException(503, "Configure INGEST_TOKEN before production ingestion")
        if not token or not hmac.compare_digest(token, expected):
            raise HTTPException(401, "Invalid ingestion token")

    @api.post("/evaluate", response_model=KnowledgeResult)
    def evaluate_one(request: EvaluationRequest):
        try:
            return evaluate_knowledge(request.case, request.run)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @api.post("/compare")
    def compare(request: ComparisonRequest):
        cases = {case.id: case for case in request.cases}
        if len(cases) != len(request.cases) or len(request.baseline) != len(cases) or len(request.candidate) != len(cases):
            raise HTTPException(422, "Supply one baseline and candidate run per unique case")
        try:
            baseline = [evaluate_knowledge(cases[run.case_id], run) for run in request.baseline]
            candidate = [evaluate_knowledge(cases[run.case_id], run) for run in request.candidate]
            comparison = compare_knowledge(baseline, candidate)
        except KeyError as exc:
            raise HTTPException(422, f"Unknown case ID: {exc.args[0]}") from exc
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        return {"comparison": comparison, "decision": gate_knowledge(candidate, min_cases=len(cases), min_pass_rate=request.min_pass_rate), "baseline": [r.model_dump() for r in baseline], "candidate": [r.model_dump() for r in candidate]}

    @api.post("/ingest", status_code=201)
    def ingest(request: EvaluationRequest, x_ai_eval_token: str | None = Header(default=None)):
        authorized(x_ai_eval_token)
        if request.run.mode != "production":
            raise HTTPException(422, "Only production runs belong on the ingestion endpoint")
        try:
            result = evaluate_knowledge(request.case, request.run)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        sanitized = redact_value(result.model_dump())
        return store.save_knowledge_event(sanitized)

    @api.get("/monitor")
    def monitor(x_ai_eval_token: str | None = Header(default=None)):
        authorized(x_ai_eval_token)
        rows = store.list_knowledge_events()
        counts = {"pass": 0, "fail": 0, "error": 0, "skipped": 0}
        latencies = []
        costs = []
        for row in rows:
            counts[row["result"]["status"]] += 1
            if row["result"].get("latency_ms") is not None:
                latencies.append(row["result"]["latency_ms"])
            if row["result"].get("cost_usd") is not None:
                costs.append(row["result"]["cost_usd"])
        latencies.sort()
        p95 = latencies[max(0, math.ceil(len(latencies) * 0.95) - 1)] if latencies else None
        return {"sample_size": len(rows), "counts": counts, "p95_latency_ms": p95, "measured_cost_usd": round(sum(costs), 6), "unknown_cost_count": len(rows) - len(costs), "recent": [{"id": row["id"], "created_at": row["created_at"], **row["result"]} for row in rows]}

    return api


class EvaluationRequest(BaseModel):
    case: KnowledgeCase
    run: KnowledgeRun


class ComparisonRequest(BaseModel):
    cases: list[KnowledgeCase] = Field(min_length=1, max_length=1000)
    baseline: list[KnowledgeRun]
    candidate: list[KnowledgeRun]
    min_pass_rate: float = Field(default=0.9, ge=0, le=1)


