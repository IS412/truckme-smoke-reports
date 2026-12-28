"""MapPage: the main map screen (the first screen after launch)."""
import time

from appium.webdriver.common.appiumby import AppiumBy

from pages.base_page import BasePage, by_label


class MapPage(BasePage):
    # The app has no testIDs, so we locate elements by their English labels.

    # Google Maps view. This label comes from the Google SDK, not from our app.
    MAP = (AppiumBy.ACCESSIBILITY_ID, "Google Map")
    LOADING = by_label("Getting current location")

    # Status lines on the splash screen. It covers the map and swallows taps.
    SPLASH = (AppiumBy.XPATH, "//*[" + " or ".join(
        f'@text="{line}"' for line in (
            "Starting Truck Me…", "Locating your truck…", "Finding services nearby…",
            "Preparing your map…", "Ready to roll",
        )
    ) + "]")

    # Top controls (the app label is "Camera", not "Cameras")
    CAMERA = by_label("Camera")
    WEIGH = by_label("Weigh")
    PARKING = by_label("Parking")

    # Search bar at the bottom, and the text box that opens after tapping it
    SEARCH_BAR = by_label("Search destination")
    # (package check: ignore text boxes that belong to the keyboard or the system)
    SEARCH_INPUT = (AppiumBy.XPATH, '//android.widget.EditText[@package="com.truckme.dev"]')

    # Bottom quick-action tiles. Tapping Fuel adds fuel pins to the map; the tiles
    # and the search bar stay, and the app exposes no "selected" state to check.
    FUEL = by_label("Fuel")
    TIRES = by_label("Tires")
    OIL_CHANGE = by_label("Oil Change")
    TRUCK_WASH = by_label("Truck Wash")

    def wait_until_loaded(self, timeout=45):
        """Wait until the map is loaded and the splash screen no longer covers it."""
        self.find(self.SEARCH_BAR, timeout)
        self.wait_until_splash_gone()
        return self

    def wait_until_splash_gone(self, timeout=20):
        """Wait until the splash text is missing 3 checks in a row.

        One check is not enough: the text blinks off briefly between lines.
        """
        deadline = time.time() + timeout
        clear_checks = 0
        while clear_checks < 3:
            if time.time() > deadline:
                raise AssertionError("Splash screen is still covering the map")
            splash_visible = self.driver.find_elements(*self.SPLASH)
            clear_checks = 0 if splash_visible else clear_checks + 1
            time.sleep(0.5)

    def open_search(self):
        """Tap 'Search destination' to open the search sheet."""
        self.tap(self.SEARCH_BAR)
        # A tap can be lost while the screen is still animating, so try once more
        if not self.is_visible(self.SEARCH_INPUT, timeout=5):
            self.tap(self.SEARCH_BAR)
            self.find(self.SEARCH_INPUT, timeout=10)

    def type_destination(self, text):
        """Type into the search box and return the text it now shows."""
        self.find(self.SEARCH_INPUT).send_keys(text)
        return self.find(self.SEARCH_INPUT).text
