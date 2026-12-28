"""Small, deterministic evaluation engine used by SDK and clients."""

from .compare import compare_reports
from .models import CheckResult, EvaluationResult, TestCase
from .runner import evaluate, evaluate_async, evaluate_batch

__all__ = ["CheckResult", "EvaluationResult", "TestCase", "compare_reports", "evaluate", "evaluate_async", "evaluate_batch"]
