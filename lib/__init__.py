"""Library utilities for test automation."""

from lib.browser_manager import create_browser, is_browser_alive
from lib.selenium_actions import (
    SeleniumActions,
    take_screenshot,
    take_screenshot_on_failure,
)

__all__ = [
    # Browser management
    'create_browser',
    'is_browser_alive',
    # Selenium Actions class
    'SeleniumActions',
    # Convenience functions (backward compatibility)
    'take_screenshot',
    'take_screenshot_on_failure',
]

