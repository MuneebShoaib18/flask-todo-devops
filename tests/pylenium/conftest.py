"""Creates the `py` fixture: one Pylenium browser per test."""
import os

import pytest
from pylenium.config import DriverConfig, PyleniumConfig
from pylenium.driver import Pylenium

REMOTE_URL = os.environ.get("SELENIUM_REMOTE_URL", "")


@pytest.fixture
def py():
    config = PyleniumConfig(
        driver=DriverConfig(remote_url=REMOTE_URL, options=["headless=new"])
    )
    browser = Pylenium(config)
    yield browser
    browser.quit()
