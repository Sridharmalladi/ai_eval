from typing import Any


def compare_reports(baseline: list[dict[str, Any]], candidate: list[dict[str, Any]]) -> dict[str, Any]:
    def summary(items):
        statuses = [item.get("status") for item in items]
        return {"cases": len(items), "passed": statuses.count("pass"), "failed": statuses.count("fail"), "errors": statuses.count("error"), "pass_rate": statuses.count("pass") / len(items) if items else None}

    before, after = summary(baseline), summary(candidate)
    return {"baseline": before, "candidate": after, "delta": {"pass_rate": (after["pass_rate"] - before["pass_rate"]) if before["pass_rate"] is not None and after["pass_rate"] is not None else None}}
