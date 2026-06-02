"""AI-powered pytest failure analysis."""

from failure_analysis.context import FailureContext, capture_failure_context

__all__ = [
    "FailureContext",
    "analyze_test_failure",
    "capture_failure_context",
]


def analyze_test_failure(context):
    from failure_analysis.service import analyze_test_failure as _analyze

    return _analyze(context)
