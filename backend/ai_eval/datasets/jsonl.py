import hashlib
import json
from collections.abc import Iterator
from pathlib import Path

from ai_eval.core.models import TestCase


class Dataset:
    def __init__(self, cases: list[TestCase], version: str = "1"):
        self.cases, self.version = cases, version
        payload = "\n".join(case.model_dump_json() for case in cases)
        self.content_hash = hashlib.sha256(payload.encode()).hexdigest()

    def __iter__(self) -> Iterator[TestCase]:
        return iter(self.cases)


def load_jsonl(path: str | Path, version: str = "1") -> Dataset:
    cases = []
    for line_number, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
            cases.append(TestCase.model_validate(record))
        except (json.JSONDecodeError, ValueError) as exc:
            raise ValueError(f"Invalid dataset record on line {line_number}: {exc}") from exc
    return Dataset(cases, version)
