import pytest

from reporting.html import add_collapsible_steps_to_report, add_screenshot_to_report


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Attach test steps and screenshots to the HTML report."""
    outcome = yield
    report = outcome.get_result()

    nodeid = getattr(item, "nodeid", "") or getattr(report, "nodeid", "")
    is_setup_teardown = (
        report.when in ("setup", "teardown")
        or "::setup" in nodeid
        or "::teardown" in nodeid
    )

    if is_setup_teardown:
        return report

    if report.when == "call":
        add_collapsible_steps_to_report(item, report)

    if report.when == "call" and hasattr(item, "_screenshots") and item._screenshots:
        if not (hasattr(item, "_test_steps") and item._test_steps):
            for screenshot_base64, screenshot_path in item._screenshots:
                add_screenshot_to_report(
                    item, report, screenshot_base64, screenshot_path, label="Screenshot"
                )

    return report


@pytest.hookimpl(tryfirst=True)
def pytest_html_results_table_row(cells, report):
    """Exclude setup/teardown phases from the HTML report table."""
    nodeid = getattr(report, "nodeid", "")

    if report.when in ("setup", "teardown"):
        cells[:] = []
        return

    if nodeid and ("::setup" in nodeid or "::teardown" in nodeid):
        cells[:] = []
