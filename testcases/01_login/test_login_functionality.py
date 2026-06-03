from POM.login.login_page_actions import LoginPageActions

from lib.validator import Validator

class TestLoginFunctionality():

    def test_login_without_password(self, browser):
        
        login_page = LoginPageActions(browser)
        login_page.enter_username("test@test.com")
        login_page.click_sign_in_button()
        error_message = login_page.get_error_message()
        Validator.compare(error_message, "Password can't be blank")

        