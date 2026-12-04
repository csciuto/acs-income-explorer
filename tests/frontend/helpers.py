"""Shared by the browser tests."""
from playwright.sync_api import Page, expect

LOAD_TIMEOUT = 45_000  # ms — CDN fetch + ~10MB Arrow data


def pick_place(page: Page, query: str, name: str):
    """Find a place with Place's search and choose the result whose text contains `name`."""
    page.fill("#place-search", query)
    page.locator(".place-item", has_text=name).first.click()
    expect(page.locator("#place-title")).to_contain_text(name.split(" ·")[0])
