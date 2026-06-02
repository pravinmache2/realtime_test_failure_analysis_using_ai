from selenium.webdriver.common.by import By

class LoginPageLocators:
    USERNAME_INPUT = (By.ID, "customer_email")
    PASSWORD_INPUT = (By.ID, "customer_password")
    LOGIN_BUTTON = (By.XPATH, "//input[@value='Sign In']")
    ERROR_MESSAGE = (By.XPATH, "//div[@class='errors']//ul//li")
    FORGOT_PASSWORD_LINK = (By.XPATH, "//a[contains(text(),'Forgot your password?')]")