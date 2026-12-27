"""The main user flow in Playwright, for comparison with Selenium.

Playwright drives the browser directly instead of through WebDriver, and
expect() keeps retrying until the page is ready, so no waits are written here.
"""
import os
import uuid

from playwright.sync_api import Page, expect

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8080")


def test_register_add_and_complete_a_task(page: Page):
    page.goto(BASE_URL)
    page.get_by_role("button", name="Create an account").click()
    page.get_by_label("Username").fill(f"pw_{uuid.uuid4().hex[:10]}")
    page.get_by_label("Password").fill("ui-test-password")
    page.get_by_role("button", name="Create account").click()

    page.get_by_label("New task").fill("Try Playwright")
    page.get_by_role("button", name="Add task").click()
    page.get_by_role("checkbox", name="Try Playwright").check()
    expect(page.locator("#summary")).to_have_text("0 of 1 still to do")
