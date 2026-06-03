import pytest

from failure_analysis.config import is_ai_failure_analysis_enabled
from failure_analysis.context import capture_failure_context
from failure_analysis.report import attach_analysis_to_report
from failure_analysis.service import analyze_test_failure
from reporting.steps import add_test_step


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """On test failure, capture context, record screenshot step, and run AI analysis."""
    outcome = yield
    report = outcome.get_result()

    nodeid = getattr(item, "nodeid", "") or getattr(report, "nodeid", "")
    if report.when in ("setup", "teardown") or "::setup" in nodeid or "::teardown" in nodeid:
        return report

    if report.when != "call" or not report.failed:
        return report

    context = capture_failure_context(item, call, report)
    item._failure_context = context

    if context.screenshot_base64:
        details = "Test failed."
        if context.screenshot_path:
            details = f"Test failed. Screenshot saved to: {context.screenshot_path}"
        add_test_step(
            item,
            "Screenshot on Failure",
            status="failed",
            details=details,
            screenshot_base64=context.screenshot_base64,
        )

    if not is_ai_failure_analysis_enabled(item.config):
        return report

    try:
        analysis_text = analyze_test_failure(context)
        attach_analysis_to_report(item, report, analysis_text)
    except Exception as e:
        print(f"[ANALYSIS ERROR] Failed to analyze failure: {e}")

    return report
