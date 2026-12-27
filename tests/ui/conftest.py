"""Browser set-up shared by every UI test."""
import os
import uuid
from pathlib import Path

import pytest
from selenium import webdriver

from pages import TodoPage

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8080")
REMOTE_URL = os.environ.get("SELENIUM_REMOTE_URL")
HEADLESS = os.environ.get("HEADLESS", "1") != "0"  # HEADLESS=0 shows the browser
REPORT_DIR = Path(os.environ.get("REPORT_DIR", "reports"))
PASSWORD = "ui-test-password"


@pytest.fixture
def driver():
    options = webdriver.ChromeOptions()
    options.add_argument("--window-size=1100,900")
    if HEADLESS:
        options.add_argument("--headless=new")
    if REMOTE_URL:
        browser = webdriver.Remote(command_executor=REMOTE_URL, options=options)
    else:
        browser = webdriver.Chrome(options=options)
    yield browser
    browser.quit()


@pytest.fixture
def page(driver):
    return TodoPage(driver, BASE_URL).open()


@pytest.fixture
def username():
    """A new name each time, so tests never clash with older data."""
    return f"ui_{uuid.uuid4().hex[:10]}"


@pytest.fixture
def user(page, username):
    page.register(username, PASSWORD)
    return username


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    """Save a screenshot at the end of each browser test, passed or failed."""
    report = yield
    driver = getattr(item, "funcargs", {}).get("driver")
    if report.when == "call" and driver:
        REPORT_DIR.mkdir(parents=True, exist_ok=True)
        driver.save_screenshot(str(REPORT_DIR / f"{report.outcome}-{item.name}.png"))
    return report
