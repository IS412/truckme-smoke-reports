import subprocess
import time
import pytest
from appium import webdriver
from appium.options.android import UiAutomator2Options
from selenium.common.exceptions import WebDriverException

APP = "com.truckme.dev"
DEVICE = "emulator-5554"


def adb(*args, check=True):
    """Run one adb command on the emulator."""
    subprocess.run(["adb", "-s", DEVICE, *args], check=check, timeout=60)


def start_session():
    """Open an Appium session with Miami GPS ready and the app closed."""
    options = UiAutomator2Options()
    options.platform_name = "Android"
    options.automation_name = "UiAutomator2"
    options.device_name = DEVICE
    options.app_package = APP
    options.app_activity = ".MainActivity"
    options.no_reset = True
    # Give the UiAutomator2 server 60 s to start (the default is 30 s)
    options.set_capability("appium:uiautomator2ServerLaunchTimeout", 60000)

    adb("wait-for-device")
    # Turn off stylus handwriting: its tutorial pops up over the app's text boxes
    adb("shell", "settings", "put", "secure", "stylus_handwriting_enabled", "0")
    # Set the emulator GPS to Miami before the app starts (order: longitude, latitude)
    adb("emu", "geo", "fix", "-80.1918", "25.7617")

    t0 = time.perf_counter()
    drv = webdriver.Remote("http://127.0.0.1:4723", options=options)
    launch_ms = (time.perf_counter() - t0) * 1000
    drv.execute_script("mobile: setGeolocation", {"latitude": 25.7617, "longitude": -80.1918, "altitude": 0})
    # Make Android read the GPS now, so the app finds a cached Miami position on cold start
    drv.execute_script("mobile: refreshGpsCache", {"timeoutMs": 20000})
    # Close the app; the map_page fixture opens it fresh
    drv.terminate_app(APP)
    print(f"\n[PERF] Session + App launch time: {launch_ms:.1f} ms")
    return drv


@pytest.fixture(scope="function")
def driver():
    """One session per test, so a lost emulator connection cannot break later tests."""
    try:
        drv = start_session()
    except WebDriverException as error:
        # The emulator sometimes drops off adb. Reconnect and try once more.
        # Only this setup is retried, never a test, so real app bugs still fail.
        print(f"\n[WARN] Setup failed, reconnecting once: {str(error)[:200]}")
        adb("reconnect", "offline", check=False)
        time.sleep(3)
        drv = start_session()

    yield drv

    try:
        drv.quit()
    except WebDriverException as error:
        print(f"\n[WARN] Session did not close cleanly: {str(error)[:200]}")
