"""Offline, deterministic retrieval evaluation commands."""

import argparse
import json
from pathlib import Path

from ai_eval.knowledge import (
    compare_knowledge_runs,
    evaluate_knowledge_runs,
    load_knowledge_cases,
    load_knowledge_runs,
)


def configure(commands):
    knowledge = commands.add_parser(
        "knowledge", help="Evaluate retrieval assistant versions offline"
    )
    actions = knowledge.add_subparsers(dest="knowledge_action", required=True)
    validate = actions.add_parser("validate", help="Validate a case dataset")
    validate.add_argument("cases", type=Path)
    run = actions.add_parser("run", help="Evaluate recorded runs against cases")
    run.add_argument("cases", type=Path)
    run.add_argument("runs", type=Path)
    compare = actions.add_parser(
        "compare", help="Compare two versions on matching cases"
    )
    compare.add_argument("cases", type=Path)
    compare.add_argument("baseline", type=Path)
    compare.add_argument("candidate", type=Path)
    compare.add_argument("--min-pass-rate", type=float, default=0.9)


def execute(args: argparse.Namespace):
    cases, digest = load_knowledge_cases(args.cases)
    if args.knowledge_action == "validate":
        print(json.dumps({"cases": len(cases), "content_hash": digest}, indent=2))
        return

    if args.knowledge_action == "run":
        results = evaluate_knowledge_runs(cases, load_knowledge_runs(args.runs))
        print(
            json.dumps(
                {"dataset_hash": digest, "results": [r.model_dump() for r in results]},
                indent=2,
            )
        )
    else:
        if not 0 <= args.min_pass_rate <= 1:
            raise ValueError("min-pass-rate must be between 0 and 1")
        report = compare_knowledge_runs(
            cases,
            load_knowledge_runs(args.baseline),
            load_knowledge_runs(args.candidate),
            min_pass_rate=args.min_pass_rate,
        )
        report["dataset_hash"] = digest
        print(json.dumps(report, indent=2))
        if report["decision"]["status"] != "PASS":
            raise SystemExit(2)
