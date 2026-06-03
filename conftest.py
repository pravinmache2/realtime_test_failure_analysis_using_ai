import pytest

from lib.browser_manager import create_browser, is_browser_alive
from lib.selenium_actions import SeleniumActions

pytest_plugins = [
    "failure_analysis.hooks",
    "reporting.hooks",
    "reporting.steps",
]


class TestConfig:
    """Configuration object that holds all command line options."""

    def __init__(self, pytestconfig):
        self.base_url = pytestconfig.getoption("--base-url")
        self.selenium_hub_url = pytestconfig.getoption("--selenium-hub-url")
        self.browser = pytestconfig.getoption("--test-browser")
        self.ai_failure_analysis = pytestconfig.getoption("--ai-failure-analysis")


def pytest_addoption(parser):
    """Add command line options for pytest."""
    parser.addoption(
        "--base-url",
        action="store",
        default="https://sauce-demo.myshopify.com/account/login",
        help="Base URL for the application under test",
    )
    parser.addoption(
        "--selenium-hub-url",
        action="store",
        default="http://127.0.0.1:4444/wd/hub",
        help="Selenium Hub URL for remote WebDriver",
    )
    parser.addoption(
        "--test-browser",
        action="store",
        default="chrome",
        choices=["chrome", "firefox"],
        help="Browser to use for testing (chrome or firefox)",
    )
    parser.addoption(
        "--ai-failure-analysis",
        action="store",
        default="N",
        choices=["Y", "N"],
        help="Run AI failure analysis on test failure (Y or N, default N)",
    )


@pytest.fixture(scope="session")
def config(pytestconfig):
    """Fixture that provides all command line options as a single configuration object."""
    return TestConfig(pytestconfig)


def pytest_sessionstart(session):
    """Open a browser with base URL when the session starts."""
    config = session.config
    base_url = config.getoption("--base-url")
    selenium_hub_url = config.getoption("--selenium-hub-url")
    browser_name = config.getoption("--test-browser")
    session._browser_instance = create_browser(selenium_hub_url, browser_name, base_url)


def pytest_sessionfinish(session, exitstatus):
    """Close the browser when the session ends."""
    try:
        if hasattr(session, "_browser_instance"):
            session._browser_instance.quit()
    except Exception:
        pass


@pytest.fixture(scope="session")
def _browser_session(config, request):
    """Session-scoped fixture that provides access to the browser instance."""
    if not hasattr(request.session, "_browser_instance"):
        request.session._browser_instance = create_browser(
            config.selenium_hub_url, config.browser, config.base_url
        )
    return request.session._browser_instance


@pytest.fixture(scope="function")
def browser(config, request):
    """Function-scoped fixture that provides the current browser instance."""
    if not hasattr(request.session, "_browser_instance"):
        request.session._browser_instance = create_browser(
            config.selenium_hub_url,
            config.browser,
            config.base_url,
            pytest_item=request.node,
        )

    browser_instance = request.session._browser_instance

    if not is_browser_alive(browser_instance):
        request.session._browser_instance = create_browser(
            config.selenium_hub_url,
            config.browser,
            config.base_url,
            pytest_item=request.node,
        )
        return request.session._browser_instance

    return browser_instance


@pytest.fixture(scope="function")
def selenium_actions(browser, request):
    """Function-scoped fixture that provides a SeleniumActions instance."""
    actions = SeleniumActions(browser, screenshot_dir="screenshots", default_timeout=10)
    actions._pytest_request = request
    return actions
