import sys
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

sys.path[:0] = [str(Path(__file__).parent.parent), str(Path(__file__).parent)]


@pytest.fixture(scope="session")
def playwright():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(playwright):
    browser = playwright.chromium.launch(channel="chromium")
    yield browser
    browser.close()


@pytest.fixture(scope="session")
def phone(playwright, browser):
    """Opens a tab in a fresh phone-sized browser profile."""
    return lambda: browser.new_context(**playwright.devices["Pixel 7"]).new_page()
