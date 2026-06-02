from POM.base import BasePage
from POM.login.login_page_locators import LoginPageLocators
from lib.selenium_actions import SeleniumActions

class LoginPageActions(BasePage):


    def __init__(self, driver):
        super().__init__(driver)
        self.locators = LoginPageLocators()
        self.actions = SeleniumActions(driver)

    def enter_username(self, username: str):
        self.actions.send_keys(self.locators.USERNAME_INPUT, username)

    def enter_password(self, password: str):
        self.actions.send_keys(self.locators.PASSWORD_INPUT, password)

    def click_sign_in_button(self):
        self.actions.click_element(self.locators.LOGIN_BUTTON)

    def get_error_message(self):
        return self.actions.get_element_text(self.locators.ERROR_MESSAGE)