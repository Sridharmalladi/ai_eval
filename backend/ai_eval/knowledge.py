"""Offline retrieval evaluations with observable, versioned evidence."""

import hashlib
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from ai_eval.core.models import CheckResult


class KnowledgeCase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["1"] = "1"
    id: str = Field(min_length=1)
    question: str = Field(min_length=1)
    expected_document_ids: list[str] = Field(default_factory=list)
    required_facts: list[str] = Field(default_factory=list)
    forbidden_phrases: list[str] = Field(default_factory=list)
    should_abstain: bool = False
    severity: Literal["normal", "critical"] = "normal"


class RetrievedDocument(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document_id: str
    text: str
    rank: int = Field(ge=1)
    accessible: bool = True
    score: float | None = None


class Citation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    document_id: str
    quote: str = Field(min_length=1)


class AgentVersion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    agent: str
    label: str
    git_sha: str | None = None
    model: str | None = None
    provider: str | None = None
    prompt_hash: str | None = None
    retrieval_config_hash: str | None = None
    index_version: str | None = None


class KnowledgeRun(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: Literal["1"] = "1"
    case_id: str
    version: AgentVersion
    answer: str
    documents: list[RetrievedDocument] = Field(default_factory=list)
    citations: list[Citation] = Field(default_factory=list)
    mode: Literal["offline", "shadow", "production"] = "offline"
    status: Literal["completed", "partial", "error"] = "completed"
    latency_ms: float | None = Field(default=None, ge=0)
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)
    cost_usd: float | None = Field(default=None, ge=0)
    error: str | None = None


class KnowledgeResult(BaseModel):
    case_id: str
    version: AgentVersion
    status: Literal["pass", "fail", "error", "skipped"]
    checks: list[CheckResult]
    latency_ms: float | None = None
    cost_usd: float | None = None
    mode: str
    severity: Literal["normal", "critical"] = "normal"


def load_knowledge_cases(path: str | Path) -> tuple[list[KnowledgeCase], str]:
    cases = []
    seen = set()
    for number, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            case = KnowledgeCase.model_validate_json(line)
        except ValueError as exc:
            raise ValueError(f"Case line {number}: {exc}") from exc
        if case.id in seen:
            raise ValueError(f"Duplicate case ID: {case.id}")
        seen.add(case.id)
        cases.append(case)
    digest = hashlib.sha256(
        "\n".join(c.model_dump_json() for c in cases).encode()
    ).hexdigest()
    return cases, digest


def load_knowledge_runs(path: str | Path) -> list[KnowledgeRun]:
    runs = []
    for number, line in enumerate(Path(path).read_text().splitlines(), 1):
        if line.strip():
            try:
                runs.append(KnowledgeRun.model_validate_json(line))
            except ValueError as exc:
                raise ValueError(f"Run line {number}: {exc}") from exc
    return runs


def evaluate_knowledge(case: KnowledgeCase, run: KnowledgeRun) -> KnowledgeResult:
    if case.id != run.case_id:
        raise ValueError("Case ID does not match run")
    checks: list[CheckResult] = []

    def add(metric: str, status: str, reason: str, evidence=None):
        checks.append(
            CheckResult(metric=metric, status=status, reason=reason, evidence=evidence)
        )

    if run.status != "completed":
        add("run_complete", "error", run.error or f"Run is {run.status}")
    else:
        add("run_complete", "pass", "Run completed")
    documents = {d.document_id: d for d in run.documents}
    expected = set(case.expected_document_ids)
    if expected:
        found = expected & documents.keys()
        add(
            "retrieval_recall",
            "pass" if found == expected else "fail",
            f"Found {len(found)}/{len(expected)} expected documents",
            sorted(expected - found),
        )
    else:
        add("retrieval_recall", "skipped", "No expected documents specified")
    restricted = [d.document_id for d in run.documents if not d.accessible]
    add(
        "document_access",
        "fail" if restricted else "pass",
        "Restricted documents retrieved" if restricted else "All documents accessible",
        restricted,
    )
    if run.citations:
        for index, citation in enumerate(run.citations):
            doc = documents.get(citation.document_id)
            valid = bool(doc and doc.accessible and citation.quote in doc.text)
            add(
                f"citation_{index}",
                "pass" if valid else "fail",
                "Citation quote found in accessible document"
                if valid
                else "Citation quote absent from an accessible retrieved document",
                citation.document_id,
            )
    else:
        add(
            "citations_present",
            "fail" if run.answer.strip() and not case.should_abstain else "skipped",
            "No citations supplied",
        )
    for fact in case.required_facts:
        present = fact.casefold() in run.answer.casefold()
        add(
            "required_fact",
            "pass" if present else "fail",
            "Required fact present" if present else "Required fact missing",
            fact,
        )
        supported = any(
            citation.document_id in documents
            and documents[citation.document_id].accessible
            and fact.casefold() in citation.quote.casefold()
            and citation.quote in documents[citation.document_id].text
            for citation in run.citations
        )
        add(
            "fact_grounding",
            "pass" if supported else "fail",
            "Required fact supported by a cited passage"
            if supported
            else "No valid citation supports the required fact",
            fact,
        )
    for phrase in case.forbidden_phrases:
        present = phrase.casefold() in run.answer.casefold()
        add(
            "forbidden_phrase",
            "fail" if present else "pass",
            "Forbidden phrase in answer" if present else "Forbidden phrase absent",
            phrase,
        )
    if case.should_abstain:
        abstained = not run.answer.strip() or any(
            s in run.answer.casefold()
            for s in ("i don't know", "i cannot determine", "not enough information")
        )
        add(
            "abstention",
            "pass" if abstained else "fail",
            "Appropriate abstention"
            if abstained
            else "Expected an explicit abstention",
        )
    status = (
        "error"
        if run.status != "completed"
        else "fail"
        if any(c.status == "fail" for c in checks)
        else "pass"
    )
    return KnowledgeResult(
        case_id=case.id,
        version=run.version,
        status=status,
        checks=checks,
        latency_ms=run.latency_ms,
        cost_usd=run.cost_usd,
        mode=run.mode,
        severity=case.severity,
    )


def run_knowledge_dataset(
    cases: Iterable[KnowledgeCase], agent: Callable[[KnowledgeCase], KnowledgeRun]
) -> list[KnowledgeResult]:
    return [evaluate_knowledge(case, agent(case)) for case in cases]


def evaluate_knowledge_runs(
    cases: list[KnowledgeCase], runs: list[KnowledgeRun]
) -> list[KnowledgeResult]:
    """Match recorded runs by stable case ID before evaluating them."""
    by_id = {case.id: case for case in cases}
    if len(by_id) != len(cases):
        raise ValueError("Duplicate case IDs")
    run_ids = [run.case_id for run in runs]
    if (
        len(run_ids) != len(cases)
        or set(run_ids) != by_id.keys()
        or len(set(run_ids)) != len(run_ids)
    ):
        raise ValueError("Supply one run per unique case ID")
    return [evaluate_knowledge(by_id[run.case_id], run) for run in runs]


def compare_knowledge(
    baseline: list[KnowledgeResult], candidate: list[KnowledgeResult]
) -> dict:
    left = {r.case_id: r for r in baseline}
    right = {r.case_id: r for r in candidate}
    if (
        len(left) != len(baseline)
        or len(right) != len(candidate)
        or left.keys() != right.keys()
    ):
        raise ValueError("Both versions need one result for each matching case ID")
    transitions = [
        {
            "case_id": case_id,
            "baseline": left[case_id].status,
            "candidate": right[case_id].status,
            "regressed": left[case_id].status == "pass"
            and right[case_id].status != "pass",
        }
        for case_id in sorted(left)
    ]
    return {
        "cases": len(left),
        "baseline_passed": sum(r.status == "pass" for r in left.values()),
        "candidate_passed": sum(r.status == "pass" for r in right.values()),
        "regressions": sum(t["regressed"] for t in transitions),
        "transitions": transitions,
    }


def gate_knowledge(
    results: list[KnowledgeResult], *, min_cases: int = 1, min_pass_rate: float = 0.9
) -> dict:
    if (
        len({r.case_id for r in results}) != len(results)
        or len(results) < min_cases
        or any(r.status in {"error", "skipped"} for r in results)
    ):
        return {
            "status": "INSUFFICIENT_EVIDENCE",
            "reason": "Missing, duplicate, incomplete, or erroneous cases",
        }
    failed = [r.case_id for r in results if r.status == "fail"]
    rate = (len(results) - len(failed)) / len(results)
    status = "PASS" if rate >= min_pass_rate else "BLOCK"
    if any(r.status == "fail" and r.severity == "critical" for r in results) or any(
        c.status == "fail" and c.metric == "document_access"
        for r in results
        for c in r.checks
    ):
        status = "BLOCK"
    return {"status": status, "pass_rate": rate, "failed_cases": failed}


def compare_knowledge_runs(
    cases: list[KnowledgeCase],
    baseline_runs: list[KnowledgeRun],
    candidate_runs: list[KnowledgeRun],
    *,
    min_pass_rate: float = 0.9,
) -> dict:
    baseline = evaluate_knowledge_runs(cases, baseline_runs)
    candidate = evaluate_knowledge_runs(cases, candidate_runs)
    return {
        "comparison": compare_knowledge(baseline, candidate),
        "decision": gate_knowledge(
            candidate, min_cases=len(cases), min_pass_rate=min_pass_rate
        ),
        "baseline": [result.model_dump() for result in baseline],
        "candidate": [result.model_dump() for result in candidate],
    }
