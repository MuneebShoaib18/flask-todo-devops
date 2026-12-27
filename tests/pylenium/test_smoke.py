"""A smoke test in Pylenium, a shorter wrapper around Selenium.

Compare it with tests/ui/pages.py: py.get() already waits for the element, so
there is no WebDriverWait.
"""
import os

BASE_URL = os.environ.get("BASE_URL", "http://localhost:8080")


def test_login_page_opens(py):
    py.visit(BASE_URL)
    py.should().have_title("To-Do")
    py.get("#auth-title").should().have_text("Log in")
    py.get("#auth-submit").should().be_visible()
