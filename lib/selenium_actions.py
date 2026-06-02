"""Selenium WebDriver actions and utilities."""

import os
from datetime import datetime
from pathlib import Path
from typing import Optional
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, WebDriverException


class SeleniumActions:
    """Class for Selenium WebDriver actions and utilities."""
    
    def __init__(self, driver: WebDriver, screenshot_dir: str = "screenshots", default_timeout: int = 10, track_steps: bool = True):
        """Initialize SeleniumActions with a WebDriver instance.
        
        Args:
            driver: WebDriver instance
            screenshot_dir: Directory to save screenshots (default: "screenshots")
            default_timeout: Default timeout for wait operations in seconds (default: 10)
            track_steps: Whether to automatically track steps in pytest HTML report (default: True)
        """
        self.driver = driver
        self.screenshot_dir = screenshot_dir
        self.default_timeout = default_timeout
        self.track_steps = track_steps
    
    def _get_locator_info(self, locator: tuple) -> dict:
        """Helper method to extract locator information for reporting.
        
        Args:
            locator: Tuple of (By strategy, locator value)
        
        Returns:
            Dictionary with locator strategy and value
        """
        additional_info = {}
        if locator and len(locator) == 2:
            # Extract locator strategy name from By constant
            by_value = locator[0]
            if by_value == By.ID:
                locator_strategy = "ID"
            elif by_value == By.NAME:
                locator_strategy = "NAME"
            elif by_value == By.CLASS_NAME:
                locator_strategy = "CLASS_NAME"
            elif by_value == By.TAG_NAME:
                locator_strategy = "TAG_NAME"
            elif by_value == By.LINK_TEXT:
                locator_strategy = "LINK_TEXT"
            elif by_value == By.PARTIAL_LINK_TEXT:
                locator_strategy = "PARTIAL_LINK_TEXT"
            elif by_value == By.CSS_SELECTOR:
                locator_strategy = "CSS_SELECTOR"
            elif by_value == By.XPATH:
                locator_strategy = "XPATH"
            else:
                locator_strategy = str(by_value)
            additional_info["Locator Strategy"] = locator_strategy
            additional_info["Locator Value"] = str(locator[1])
        return additional_info
    
    def take_screenshot(self, filename: Optional[str] = None, attach_to_report: bool = True) -> str:
        """Take a screenshot of the current browser window.
        
        Args:
            filename: Optional custom filename. If not provided, generates timestamp-based name
            attach_to_report: Whether to automatically attach screenshot to pytest HTML report (default: True)
        
        Returns:
            Full path to the saved screenshot file
        
        Raises:
            WebDriverException: If screenshot cannot be taken
        """
        # Create screenshot directory if it doesn't exist
        Path(self.screenshot_dir).mkdir(parents=True, exist_ok=True)
        
        # Generate filename if not provided
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            filename = f"screenshot_{timestamp}.png"
        
        # Ensure filename has .png extension
        if not filename.endswith('.png'):
            filename = f"{filename}.png"
        
        # Full path to screenshot
        screenshot_path = os.path.join(self.screenshot_dir, filename)
        
        # Take screenshot
        try:
            self.driver.save_screenshot(screenshot_path)
            screenshot_path = os.path.abspath(screenshot_path)
            
            # Add screenshot to test step if step tracking is enabled
            if attach_to_report and hasattr(self, '_pytest_request'):
                try:
                    # Get base64 encoded screenshot
                    screenshot_base64 = self.driver.get_screenshot_as_base64()
                    
                    # Add screenshot to test step instead of extras
                    if self.track_steps:
                        try:
                            from reporting import add_test_step
                            step_desc = f"Take screenshot: {filename}"
                            add_test_step(
                                self._pytest_request.node,
                                step_desc,
                                status="passed",
                                details=f"Screenshot saved to: {screenshot_path}",
                                screenshot_base64=screenshot_base64
                            )
                        except Exception:
                            # Fallback: store for later if step tracking fails
                            item = self._pytest_request.node
                            if not hasattr(item, '_screenshots'):
                                item._screenshots = []
                            item._screenshots.append((screenshot_base64, screenshot_path))
                    else:
                        # If step tracking is disabled, store for later
                        item = self._pytest_request.node
                        if not hasattr(item, '_screenshots'):
                            item._screenshots = []
                        item._screenshots.append((screenshot_base64, screenshot_path))
                except Exception as e:
                    # If attachment fails, log but don't fail the screenshot
                    print(f"[SCREENSHOT] Screenshot saved but failed to attach to report: {e}")
            
            return screenshot_path
        except Exception as e:
            raise WebDriverException(f"Failed to take screenshot: {str(e)}")
    
    def take_screenshot_on_failure(self, test_name: str) -> str:
        """Take a screenshot with test name for failure cases.
        
        Args:
            test_name: Name of the test (typically from pytest)
        
        Returns:
            Full path to the saved screenshot file
        """
        # Sanitize test name for filename
        safe_name = test_name.replace("::", "_").replace(" ", "_").replace("/", "_")
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        filename = f"FAILED_{safe_name}_{timestamp}.png"
        
        return self.take_screenshot(filename)
    
    def wait_for_element(
        self,
        locator: tuple,
        timeout: Optional[int] = None,
        element_name: Optional[str] = None
    ):
        """Wait for an element to be present and visible.
        
        Args:
            locator: Tuple of (By strategy, locator value), e.g., (By.ID, "my-id")
            timeout: Maximum time to wait in seconds (uses default_timeout if not provided)
            element_name: Optional name for error messages
        
        Returns:
            WebElement if found
        
        Raises:
            TimeoutException: If element is not found within timeout
        """
        timeout = timeout or self.default_timeout
        step_desc = f"Wait for element: {element_name or str(locator)}"
        try:
            element = WebDriverWait(self.driver, timeout).until(
                EC.presence_of_element_located(locator)
            )
            # Report the action if step tracking is enabled
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="passed",
                        additional_info=additional_info if additional_info else None
                    )
                except Exception:
                    pass  # If step tracking fails, don't break the test
            return element
        except TimeoutException:
            name = element_name or f"Element with locator {locator}"
            error_msg = f"{name} not found within {timeout} seconds"
            # Report failure if step tracking is enabled
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="failed",
                        details=error_msg,
                        additional_info=additional_info if additional_info else None
                    )
                except Exception:
                    pass
            raise TimeoutException(error_msg)
    
    def wait_for_element_visible(
        self,
        locator: tuple,
        timeout: Optional[int] = None,
        element_name: Optional[str] = None
    ):
        """Wait for an element to be visible.
        
        Args:
            locator: Tuple of (By strategy, locator value), e.g., (By.ID, "my-id")
            timeout: Maximum time to wait in seconds (uses default_timeout if not provided)
            element_name: Optional name for error messages
        
        Returns:
            WebElement if found and visible
        
        Raises:
            TimeoutException: If element is not visible within timeout
        """
        timeout = timeout or self.default_timeout
        step_desc = f"Wait for element visible: {element_name or str(locator)}"
        try:
            element = WebDriverWait(self.driver, timeout).until(
                EC.visibility_of_element_located(locator)
            )
            # Report the action if step tracking is enabled
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="passed",
                        additional_info=additional_info if additional_info else None
                    )
                except Exception:
                    pass  # If step tracking fails, don't break the test
            return element
        except TimeoutException:
            name = element_name or f"Element with locator {locator}"
            error_msg = f"{name} not visible within {timeout} seconds"
            # Report failure if step tracking is enabled
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="failed",
                        details=error_msg,
                        additional_info=additional_info if additional_info else None
                    )
                except Exception:
                    pass
            raise TimeoutException(error_msg)
    
    def wait_for_element_clickable(
        self,
        locator: tuple,
        timeout: Optional[int] = None,
        element_name: Optional[str] = None
    ):
        """Wait for an element to be clickable.
        
        Args:
            locator: Tuple of (By strategy, locator value), e.g., (By.ID, "my-id")
            timeout: Maximum time to wait in seconds (uses default_timeout if not provided)
            element_name: Optional name for error messages
        
        Returns:
            WebElement if found and clickable
        
        Raises:
            TimeoutException: If element is not clickable within timeout
        """
        timeout = timeout or self.default_timeout
        step_desc = f"Wait for element clickable: {element_name or str(locator)}"
        try:
            element = WebDriverWait(self.driver, timeout).until(
                EC.element_to_be_clickable(locator)
            )
            # Report the action if step tracking is enabled
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="passed",
                        additional_info=additional_info if additional_info else None
                    )
                except Exception:
                    pass  # If step tracking fails, don't break the test
            return element
        except TimeoutException:
            name = element_name or f"Element with locator {locator}"
            error_msg = f"{name} not clickable within {timeout} seconds"
            # Report failure if step tracking is enabled
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="failed",
                        details=error_msg,
                        additional_info=additional_info if additional_info else None
                    )
                except Exception:
                    pass
            raise TimeoutException(error_msg)
    
    def click_element(self, locator: tuple, timeout: Optional[int] = None, element_name: Optional[str] = None):
        """Click an element after waiting for it to be clickable.
        
        Args:
            locator: Tuple of (By strategy, locator value), e.g., (By.ID, "my-id")
            timeout: Maximum time to wait in seconds (uses default_timeout if not provided)
            element_name: Optional name for error messages
        
        Raises:
            TimeoutException: If element is not clickable within timeout
        """
        step_desc = f"Click element: {element_name or str(locator)}"
        try:
            element = self.wait_for_element_clickable(locator, timeout, element_name)
            element.click()
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    add_test_step(self._pytest_request.node, step_desc, status="passed", additional_info=additional_info if additional_info else None)
                except Exception:
                    pass  # If step tracking fails, don't break the test
        except Exception as e:
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    add_test_step(self._pytest_request.node, step_desc, status="failed", details=str(e), additional_info=additional_info if additional_info else None)
                except Exception:
                    pass
            raise
    
    def hover_element(self, locator: tuple, timeout: Optional[int] = None, element_name: Optional[str] = None):
        """Hover over an element after waiting for it to be visible.
        
        Args:
            locator: Tuple of (By strategy, locator value), e.g., (By.ID, "my-id")
            timeout: Maximum time to wait in seconds (uses default_timeout if not provided)
            element_name: Optional name for error messages
        
        Raises:
            TimeoutException: If element is not visible within timeout
        """
        step_desc = f"Hover over element: {element_name or str(locator)}"
        try:
            element = self.wait_for_element_visible(locator, timeout, element_name)
            ActionChains(self.driver).move_to_element(element).perform()
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    add_test_step(self._pytest_request.node, step_desc, status="passed", additional_info=additional_info if additional_info else None)
                except Exception:
                    pass  # If step tracking fails, don't break the test
        except Exception as e:
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    add_test_step(self._pytest_request.node, step_desc, status="failed", details=str(e), additional_info=additional_info if additional_info else None)
                except Exception:
                    pass
            raise
    
    def send_keys(
        self,
        locator: tuple,
        text: str,
        timeout: Optional[int] = None,
        element_name: Optional[str] = None,
    ):
        """Send keys to an element without clearing it first."""
        self.send_keys_to_element(
            locator,
            text,
            timeout=timeout,
            clear_first=False,
            element_name=element_name,
        )

    def clear_and_send_keys(
        self,
        locator: tuple,
        text: str,
        timeout: Optional[int] = None,
        element_name: Optional[str] = None,
    ):
        """Clear an element, then send keys."""
        self.send_keys_to_element(
            locator,
            text,
            timeout=timeout,
            clear_first=True,
            element_name=element_name,
        )

    def send_keys_to_element(
        self,
        locator: tuple,
        text: str,
        timeout: Optional[int] = None,
        clear_first: bool = True,
        element_name: Optional[str] = None,
    ):
        """Send keys to an element after waiting for it to be visible.
        
        Args:
            locator: Tuple of (By strategy, locator value), e.g., (By.ID, "my-id")
            text: Text to send
            timeout: Maximum time to wait in seconds (uses default_timeout if not provided)
            clear_first: Whether to clear the field first (default: True)
            element_name: Optional name for error messages
        
        Raises:
            TimeoutException: If element is not visible within timeout
        """
        if clear_first:
            step_desc = f"Clear and send keys to element: {element_name or str(locator)}"
        else:
            step_desc = f"Send keys to element: {element_name or str(locator)}"
        try:
            element = self.wait_for_element_visible(locator, timeout, element_name)
            if clear_first:
                element.clear()
            element.send_keys(text)
            if self.track_steps and hasattr(self, "_pytest_request"):
                try:
                    from reporting import add_test_step

                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    additional_info["Text"] = text[:100] + ("..." if len(text) > 100 else "")
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="passed",
                        additional_info=additional_info,
                    )
                except Exception:
                    pass
        except Exception as e:
            if self.track_steps and hasattr(self, "_pytest_request"):
                try:
                    from reporting import add_test_step

                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="failed",
                        details=str(e),
                        additional_info=additional_info if additional_info else None,
                    )
                except Exception:
                    pass
            raise
    
    def clear_element(
        self,
        locator: tuple,
        timeout: Optional[int] = None,
        element_name: Optional[str] = None
    ):
        """Clear an element after waiting for it to be visible.
        
        Args:
            locator: Tuple of (By strategy, locator value), e.g., (By.ID, "my-id")
            timeout: Maximum time to wait in seconds (uses default_timeout if not provided)
            element_name: Optional name for error messages
        
        Raises:
            TimeoutException: If element is not visible within timeout
        """
        step_desc = f"Clear element: {element_name or str(locator)}"
        try:
            element = self.wait_for_element_visible(locator, timeout, element_name)
            element.clear()
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="passed",
                        additional_info=additional_info if additional_info else None
                    )
                except Exception:
                    pass  # If step tracking fails, don't break the test
        except Exception as e:
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="failed",
                        details=str(e),
                        additional_info=additional_info if additional_info else None
                    )
                except Exception:
                    pass
            raise
    
    def get_element_text(
        self,
        locator: tuple,
        timeout: Optional[int] = None,
        element_name: Optional[str] = None
    ) -> str:
        """Get text from an element after waiting for it to be visible.
        
        Args:
            locator: Tuple of (By strategy, locator value), e.g., (By.ID, "my-id")
            timeout: Maximum time to wait in seconds (uses default_timeout if not provided)
            element_name: Optional name for error messages
        
        Returns:
            Text content of the element
        
        Raises:
            TimeoutException: If element is not visible within timeout
        """
        step_desc = f"Get element text: {element_name or str(locator)}"
        try:
            element = self.wait_for_element_visible(locator, timeout, element_name)
            text = element.text
            # Report the action if step tracking is enabled
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    additional_info["Text"] = text[:100] + ('...' if len(text) > 100 else '')
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="passed",
                        additional_info=additional_info if additional_info else None
                    )
                except Exception:
                    pass  # If step tracking fails, don't break the test
            return text
        except Exception as e:
            # Report failure if step tracking is enabled
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="failed",
                        details=str(e),
                        additional_info=additional_info if additional_info else None
                    )
                except Exception:
                    pass
            raise
    
    def is_element_present(self, locator: tuple, timeout: Optional[int] = None, element_name: Optional[str] = None) -> bool:
        """Check if an element is present on the page.
        
        Args:
            locator: Tuple of (By strategy, locator value), e.g., (By.ID, "my-id")
            timeout: Maximum time to wait in seconds (uses default_timeout if not provided)
            element_name: Optional name for error messages
        
        Returns:
            True if element is present, False otherwise
        """
        timeout = timeout or self.default_timeout
        step_desc = f"Check element presence: {element_name or str(locator)}"
        is_present = False
        try:
            self.wait_for_element(locator, timeout, element_name)
            is_present = True
        except TimeoutException:
            is_present = False
        finally:
            # Report the action if step tracking is enabled
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    additional_info["Result"] = "Present" if is_present else "Not Present"
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="passed",
                        additional_info=additional_info if additional_info else None
                    )
                except Exception:
                    pass  # If step tracking fails, don't break the test
        
        return is_present
    
    def is_element_visible(self, locator: tuple, timeout: Optional[int] = None, element_name: Optional[str] = None) -> bool:
        """Check if an element is visible on the page.
        
        Args:
            locator: Tuple of (By strategy, locator value), e.g., (By.ID, "my-id")
            timeout: Maximum time to wait in seconds (uses default_timeout if not provided)
        
        Returns:
            True if element is visible, False otherwise
        """
        timeout = timeout or self.default_timeout
        step_desc = f"Check element visibility: {element_name or str(locator)}"
        is_visible = False
        try:
            self.wait_for_element_visible(locator, timeout, element_name)
            is_visible = True
        except TimeoutException:
            is_visible = False
        finally:
            # Report the action if step tracking is enabled
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    additional_info["Result"] = "Visible" if is_visible else "Not Visible"
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="passed",
                        additional_info=additional_info if additional_info else None
                    )
                except Exception:
                    pass  # If step tracking fails, don't break the test
        
        return is_visible
    
    def scroll_to_element(
        self,
        locator: tuple,
        timeout: Optional[int] = None,
        element_name: Optional[str] = None
    ):
        """Scroll to an element to make it visible.
        
        Args:
            locator: Tuple of (By strategy, locator value), e.g., (By.ID, "my-id")
            timeout: Maximum time to wait in seconds (uses default_timeout if not provided)
            element_name: Optional name for error messages
        
        Raises:
            TimeoutException: If element is not found within timeout
        """
        step_desc = f"Scroll to element: {element_name or str(locator)}"
        try:
            element = self.wait_for_element(locator, timeout, element_name)
            self.driver.execute_script("arguments[0].scrollIntoView(true);", element)
            # Report the action if step tracking is enabled
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="passed",
                        additional_info=additional_info if additional_info else None
                    )
                except Exception:
                    pass  # If step tracking fails, don't break the test
        except Exception as e:
            # Report failure if step tracking is enabled
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = self._get_locator_info(locator)
                    if element_name:
                        additional_info["Element Name"] = element_name
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="failed",
                        details=str(e),
                        additional_info=additional_info if additional_info else None
                    )
                except Exception:
                    pass
            raise
    
    def wait_for_page_load(self, timeout: int = 30):
        """Wait for the page to finish loading.
        
        Args:
            timeout: Maximum time to wait in seconds (default: 30)
        
        Raises:
            TimeoutException: If page doesn't load within timeout
        """
        step_desc = "Wait for page load"
        try:
            WebDriverWait(self.driver, timeout).until(
                lambda d: d.execute_script("return document.readyState") == "complete"
            )
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    add_test_step(self._pytest_request.node, step_desc, status="passed")
                except Exception:
                    pass
        except Exception as e:
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    add_test_step(self._pytest_request.node, step_desc, status="failed", details=str(e))
                except Exception:
                    pass
            raise
    
    def get_current_url(self) -> str:
        """Get the current URL of the browser.
        
        Returns:
            Current URL as a string
        
        Raises:
            WebDriverException: If URL cannot be retrieved
        """
        step_desc = "Get current URL"
        try:
            current_url = self.driver.current_url
            # Report the action if step tracking is enabled
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    additional_info = {"URL": current_url}
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="passed",
                        additional_info=additional_info
                    )
                except Exception:
                    pass  # If step tracking fails, don't break the test
            return current_url
        except Exception as e:
            # Report failure if step tracking is enabled
            if self.track_steps and hasattr(self, '_pytest_request'):
                try:
                    from reporting import add_test_step
                    add_test_step(
                        self._pytest_request.node,
                        step_desc,
                        status="failed",
                        details=str(e)
                    )
                except Exception:
                    pass
            raise WebDriverException(f"Failed to get current URL: {str(e)}")


# Convenience functions that maintain backward compatibility
def take_screenshot(driver: WebDriver, filename: Optional[str] = None, screenshot_dir: str = "screenshots") -> str:
    """Convenience function for taking screenshots."""
    actions = SeleniumActions(driver, screenshot_dir)
    return actions.take_screenshot(filename)


def take_screenshot_on_failure(driver: WebDriver, test_name: str, screenshot_dir: str = "screenshots") -> str:
    """Convenience function for taking failure screenshots."""
    actions = SeleniumActions(driver, screenshot_dir)
    return actions.take_screenshot_on_failure(test_name)
