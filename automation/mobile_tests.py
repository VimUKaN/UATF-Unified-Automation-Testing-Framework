from appium import webdriver
from appium.options.android import UiAutomator2Options


def test_android_settings_app():
    options = UiAutomator2Options()
    options.platform_name = "Android"
    options.device_name = "Android Emulator"
    options.automation_name = "UiAutomator2"

    # Open Android Settings (native app)
    options.app_package = "com.android.settings"
    options.app_activity = ".Settings"

    driver = webdriver.Remote("http://127.0.0.1:4723", options=options)

    try:
        # If app opened, we consider it PASS
        return "PASS", "Mobile Test: Settings app launched successfully"
    finally:
        driver.quit()
