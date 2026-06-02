from contextlib import contextmanager
from datetime import datetime

import pytest


def add_test_step(
    item,
    step_description,
    status="passed",
    details=None,
    screenshot_base64=None,
    additional_info=None,
):
    """Add a test step to be displayed in the HTML report."""
    if not hasattr(item, "_test_steps"):
        item._test_steps = []

    item._test_steps.append(
        {
            "description": step_description,
            "status": status,
            "details": details or "",
            "screenshot": screenshot_base64,
            "timestamp": datetime.now().strftime("%H:%M:%S.%f")[:-3],
            "additional_info": additional_info,
        }
    )


@pytest.fixture
def test_step(request):
    """Context manager fixture to automatically track test steps in the HTML report."""
    item = request.node

    @contextmanager
    def _test_step_context(step_description, capture_screenshot=False, additional_info=None):
        start_time = datetime.now()
        status = "passed"
        details = ""
        screenshot_base64 = None

        try:
            yield
        except Exception as e:
            status = "failed"
            details = f"Error: {str(e)}"
            raise
        finally:
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            details = f"{details} (Duration: {duration:.2f}s)".strip()

            if capture_screenshot and hasattr(item.session, "_browser_instance"):
                try:
                    browser = item.session._browser_instance
                    screenshot_base64 = browser.get_screenshot_as_base64()
                except Exception:
                    pass

            add_test_step(
                item,
                step_description,
                status,
                details,
                screenshot_base64,
                additional_info,
            )

    return _test_step_context
