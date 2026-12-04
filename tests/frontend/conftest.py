"""
Browser tests for docs/index.html via Playwright.
Requires: pytest-playwright + `playwright install chromium`
Requires internet access for CDN scripts (D3, Apache Arrow).
"""
import pytest
from playwright.sync_api import Page
from helpers import LOAD_TIMEOUT


@pytest.fixture(autouse=True)
def app(page: Page, static_server: str):
    page.set_default_timeout(LOAD_TIMEOUT)
    page.goto(static_server)
    page.wait_for_selector("#loading", state="hidden", timeout=LOAD_TIMEOUT)


@pytest.fixture
def mobile_page(browser, static_server: str):
    ctx = browser.new_context(
        viewport={"width": 390, "height": 844},
        device_scale_factor=3,
        is_mobile=True,
        has_touch=True,
    )
    pg = ctx.new_page()
    pg.set_default_timeout(45_000)
    pg.goto(static_server)
    pg.wait_for_selector("#loading", state="hidden", timeout=45_000)
    yield pg
    ctx.close()
