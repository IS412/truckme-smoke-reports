"""BasePage: shared helpers that every page object inherits."""
from appium.webdriver.common.appiumby import AppiumBy
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait


def by_label(label):
    """Build a locator that matches an element by its text OR accessibility label.

    React Native may put the same label in either place, so we accept both.
    """
    return (AppiumBy.XPATH, f'//*[@text="{label}" or @content-desc="{label}"]')


class BasePage:
    def __init__(self, driver, timeout=15):
        self.driver = driver    # the Appium session
        self.timeout = timeout  # default number of seconds to wait

    def find(self, locator, timeout=None):
        """Wait until the element is visible, then return it."""
        wait = WebDriverWait(self.driver, timeout or self.timeout)
        return wait.until(
            EC.visibility_of_element_located(locator),
            message=f"Element not visible: {locator}",
        )

    def tap(self, locator):
        """Wait for the element, then tap it."""
        self.find(locator).click()

    def is_visible(self, locator, timeout=None):
        """Return True if the element appears in time, otherwise False."""
        try:
            self.find(locator, timeout)
            return True
        except TimeoutException:
            return False

    def is_gone(self, locator, timeout=None):
        """Return True if the element disappears in time, otherwise False."""
        try:
            WebDriverWait(self.driver, timeout or self.timeout).until(
                EC.invisibility_of_element_located(locator)
            )
            return True
        except TimeoutException:
            return False
