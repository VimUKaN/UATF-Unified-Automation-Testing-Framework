from .driver import create_driver
from datetime import datetime
import os

SCREENSHOT_FOLDER = "screenshots"

if not os.path.exists(SCREENSHOT_FOLDER):
    os.makedirs(SCREENSHOT_FOLDER)


def test_example():
    driver = create_driver()
    try:
        driver.get("https://example.com")
        title = driver.title

        if "Example" in title:
            return "PASS", f"Title: {title}"
        else:
            screenshot_path = save_screenshot(driver, "example")
            return "FAIL", f"Title: {title} | Screenshot: {screenshot_path}"
    finally:
        driver.quit()


def test_google():
    driver = create_driver()
    try:
        driver.get("https://www.google.com")
        title = driver.title

        if "Google" in title:
            return "PASS", f"Title: {title}"
        else:
            screenshot_path = save_screenshot(driver, "google")
            return "FAIL", f"Title: {title} | Screenshot: {screenshot_path}"
    finally:
        driver.quit()


def save_screenshot(driver, test_name):
    filename = f"{test_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
    path = os.path.join(SCREENSHOT_FOLDER, filename)
    driver.save_screenshot(path)
    return path
