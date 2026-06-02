"""Base page class for Page Object Model pattern."""

from typing import Optional
from selenium.webdriver.remote.webdriver import WebDriver
from lib.selenium_actions import SeleniumActions


class BasePage(SeleniumActions):
    """Base page class that provides common functionality for all page objects.
    
    This class inherits from SeleniumActions to provide all common web driver actions
    and adds page-specific methods that are common across all pages.
    """
    
    def __init__(self, driver: WebDriver, screenshot_dir: str = "screenshots", default_timeout: int = 10):
        """Initialize BasePage with WebDriver instance.
        
        Args:
            driver: WebDriver instance
            screenshot_dir: Directory to save screenshots (default: "screenshots")
            default_timeout: Default timeout for wait operations in seconds (default: 10)
        """
        super().__init__(driver, screenshot_dir, default_timeout)
        self.driver = driver
    
    def get_current_url(self) -> str:
        """Get the current page URL.
        
        Returns:
            Current page URL as string
        """
        return self.driver.current_url
    
    def get_page_title(self) -> str:
        """Get the current page title.
        
        Returns:
            Current page title as string
        """
        return self.driver.title
    
    def navigate_to(self, url: str):
        """Navigate to a specific URL.
        
        Args:
            url: URL to navigate to
        """
        self.driver.get(url)
        self.wait_for_page_load()
    
    def go_back(self):
        """Navigate back in browser history."""
        self.driver.back()
        self.wait_for_page_load()
    
    def go_forward(self):
        """Navigate forward in browser history."""
        self.driver.forward()
        self.wait_for_page_load()
    
    def refresh_page(self):
        """Refresh the current page."""
        self.driver.refresh()
        self.wait_for_page_load()
    
    def switch_to_window(self, window_handle: str):
        """Switch to a specific window by handle.
        
        Args:
            window_handle: Window handle to switch to
        """
        self.driver.switch_to.window(window_handle)
    
    def get_all_window_handles(self) -> list:
        """Get all window handles.
        
        Returns:
            List of window handles
        """
        return list(self.driver.window_handles)
    
    def switch_to_newest_window(self):
        """Switch to the newest window (last opened).
        
        Returns:
            Window handle of the newest window
        """
        handles = self.get_all_window_handles()
        if handles:
            self.switch_to_window(handles[-1])
            return handles[-1]
        return None
    
    def close_current_window(self):
        """Close the current window."""
        self.driver.close()
    
    def switch_to_iframe(self, locator: Optional[tuple] = None):
        """Switch to an iframe.
        
        Args:
            locator: Optional tuple of (By strategy, locator value) for iframe element.
                     If None, switches to default content.
        """
        if locator:
            iframe = self.wait_for_element(locator)
            self.driver.switch_to.frame(iframe)
        else:
            self.driver.switch_to.default_content()
    
    def switch_to_default_content(self):
        """Switch back to default content (out of iframe)."""
        self.driver.switch_to.default_content()
    
    def get_page_source(self) -> str:
        """Get the page source HTML.
        
        Returns:
            Page source as string
        """
        return self.driver.page_source
    
    def execute_javascript(self, script: str, *args):
        """Execute JavaScript on the page.
        
        Args:
            script: JavaScript code to execute
            *args: Arguments to pass to the script
            
        Returns:
            Result of JavaScript execution
        """
        return self.driver.execute_script(script, *args)

