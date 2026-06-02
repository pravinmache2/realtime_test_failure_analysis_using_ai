"""Browser management utilities for Selenium WebDriver."""

from typing import Optional
from selenium import webdriver
from selenium.webdriver.remote.webdriver import WebDriver


def create_browser(selenium_hub_url: str, browser_name: str, base_url: str, pytest_item: Optional[object] = None) -> WebDriver:
    """Create a new browser instance and navigate to base URL.
    
    Args:
        selenium_hub_url: URL of the Selenium Hub
        browser_name: Name of the browser ('chrome' or 'firefox')
        base_url: Base URL to navigate to after browser creation
        pytest_item: Optional pytest item (test node) for reporting actions
    
    Returns:
        WebDriver instance
    """
    # Validate and fix common URL mistakes
    hub_url = selenium_hub_url.strip()
    # Remove trailing /ui/ if present (common mistake - UI endpoint vs WebDriver endpoint)
    if hub_url.endswith('/ui/'):
        hub_url = hub_url.replace('/ui/', '/wd/hub')
    # Ensure /wd/hub is present for Selenium Grid 4.x
    elif not hub_url.endswith('/wd/hub') and not hub_url.endswith('/wd/hub/'):
        if hub_url.endswith('/'):
            hub_url = hub_url.rstrip('/')
        hub_url = f"{hub_url}/wd/hub"
    
    # Create browser options based on browser name
    if browser_name == "chrome":
        options = webdriver.ChromeOptions()
    else:  # firefox
        options = webdriver.FirefoxOptions()
    
    # Create remote WebDriver
    driver = webdriver.Remote(
        command_executor=hub_url,
        options=options
    )
    
    # Navigate to base URL
    driver.get(base_url)
    
    # Report navigation action if pytest_item is provided
    if pytest_item is not None:
        try:
            from reporting import add_test_step

            add_test_step(
                pytest_item,
                f"Navigate to base URL",
                status="passed",
                additional_info={"URL": base_url, "Browser": browser_name}
            )
        except Exception:
            pass  # If step tracking fails, don't break the browser creation
    
    return driver


def is_browser_alive(browser_instance: WebDriver) -> bool:
    """Check if browser instance is still active.
    
    Args:
        browser_instance: WebDriver instance to check
    
    Returns:
        True if browser is alive, False otherwise
    """
    try:
        browser_instance.current_url
        return True
    except Exception:
        return False

