import inspect
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class FailureContext:
    test_code: str
    failure_text: str
    exception_info: object | None
    screenshot_base64: str | None = None
    screenshot_path: str | None = None
    page_html: str | None = None


def capture_failure_context(item, call, report) -> FailureContext:
    """Collect test failure data from the pytest item and optional browser session."""
    try:
        test_code = inspect.getsource(item.obj)
    except (OSError, TypeError):
        test_code = str(item.obj)

    context = FailureContext(
        test_code=test_code,
        failure_text=report.longreprtext,
        exception_info=call.excinfo,
    )

    if not hasattr(item.session, "_browser_instance"):
        return context

    browser = item.session._browser_instance
    try:
        context.screenshot_base64 = browser.get_screenshot_as_base64()

        screenshot_dir = "screenshots"
        Path(screenshot_dir).mkdir(parents=True, exist_ok=True)
        test_name = item.nodeid.replace("::", "_").replace("/", "_").replace("\\", "_")
        screenshot_filename = f"FAILED_{test_name}.png"
        context.screenshot_path = os.path.join(screenshot_dir, screenshot_filename)
        browser.save_screenshot(context.screenshot_path)
        context.page_html = browser.page_source
    except Exception as e:
        import traceback

        print(f"[FAILURE CONTEXT ERROR] Failed to capture browser state: {e}")
        traceback.print_exc()

    return context
