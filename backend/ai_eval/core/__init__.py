"""Small, deterministic evaluation engine used by SDK and clients."""

from .models import CheckResult, EvaluationResult, TestCase
from .runner import evaluate, evaluate_async, evaluate_batch

__all__ = ["CheckResult", "EvaluationResult", "TestCase", "evaluate", "evaluate_async", "evaluate_batch"]
