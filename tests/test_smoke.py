"""Smoke tests: is the app alive, and do its main controls respond?"""
import time

import pytest

from pages.map_page import MapPage
from utils.perf import get_meminfo_mb

APP = "com.truckme.dev"
RUNNING_IN_FOREGROUND = 4  # Appium's code for "app is open on screen"


@pytest.fixture
def map_page(driver):
    """Open the app (closed by the driver fixture) and wait for a fresh map screen."""
    # The live map never stops moving, so don't wait long for the UI to be idle.
    driver.update_settings({"waitForIdleTimeout": 500})

    start = time.perf_counter()
    driver.activate_app(APP)
    page = MapPage(driver).wait_until_loaded()
    print(f"\n[PERF] Cold start to usable map: {time.perf_counter() - start:.1f} s")
    return page


def assert_app_running(driver):
    """Fail if the app crashed, closed or went to the background."""
    assert driver.query_app_state(APP) == RUNNING_IN_FOREGROUND, "App is not in the foreground"


def test_app_launches(driver, map_page):
    """The app opens, stays active, and we log its RAM usage."""
    assert_app_running(driver)
    assert driver.current_package == APP

    ram_mb = get_meminfo_mb(APP)
    print(f"[PERF] RAM (TOTAL PSS): {ram_mb:.1f} MB")
    assert ram_mb > 0


def test_map_loads_with_top_controls(driver, map_page):
    """GPS is resolved, the map is shown, and the top buttons are visible."""
    # Confirm the emulator is really in Florida (Miami is about 25.76, -80.19).
    location = driver.execute_script("mobile: getGeolocation")
    assert 24 < location["latitude"] < 31.1, f"Not in Florida: {location}"
    assert -88 < location["longitude"] < -79, f"Not in Florida: {location}"

    assert map_page.is_gone(map_page.LOADING), "Still getting current location"
    assert map_page.is_visible(map_page.MAP), "Google map is not visible"
    for button in (map_page.CAMERA, map_page.WEIGH, map_page.PARKING):
        assert map_page.is_visible(button), f"Top control missing: {button}"


def test_search_destination_opens(driver, map_page):
    """Tapping the search bar opens a text box that accepts typing."""
    map_page.open_search()
    assert map_page.is_visible(map_page.SEARCH_INPUT), "Search box did not open"
    assert map_page.type_destination("Orlando") == "Orlando", "Text was not typed into the search box"
    assert_app_running(driver)


@pytest.mark.parametrize("name", ["CAMERA", "WEIGH", "PARKING"])
def test_top_control_responds(driver, map_page, name):
    """Turning on a map layer hides the bottom tiles, which proves the tap worked."""
    button = getattr(map_page, name)
    assert map_page.is_visible(map_page.TIRES), "Bottom tiles were not visible at start"

    map_page.tap(button)

    assert map_page.is_gone(map_page.TIRES), f"{name} did not respond to the tap"
    assert map_page.is_visible(button), f"{name} disappeared after the tap"
    assert_app_running(driver)


def test_bottom_tiles_visible_and_fuel_responds(driver, map_page):
    """The main tiles are shown, and tapping Fuel does not break the screen."""
    for tile in (map_page.FUEL, map_page.TIRES, map_page.OIL_CHANGE, map_page.TRUCK_WASH):
        assert map_page.is_visible(tile), f"Tile missing: {tile}"

    map_page.tap(map_page.FUEL)

    time.sleep(2)  # nothing on screen to wait for, so allow time for a crash to show
    assert map_page.is_visible(map_page.FUEL), "Fuel tile disappeared after the tap"
    assert_app_running(driver)
