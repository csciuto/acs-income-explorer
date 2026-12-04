"""The help page."""
from playwright.sync_api import Page, expect


class TestHelp:
    def test_help_link_opens_the_guide(self, page: Page, static_server: str):
        link = page.locator("#help-link")
        expect(link).to_have_attribute("href", "help.html")
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(static_server + "/help.html")
        expect(page.locator("h1")).to_contain_text("How to use")
        imgs = page.locator("main img")
        assert imgs.count() == 7
        for i in range(imgs.count()):
            img = imgs.nth(i)
            img.scroll_into_view_if_needed()
            page.wait_for_function("el => el.complete && el.naturalWidth > 0", arg=img.element_handle())
            assert img.get_attribute("alt")
        for a in page.locator("nav.toc a").all():
            assert page.locator(a.get_attribute("href")).count() == 1
        assert errors == []

    def test_phones_get_phone_clips(self, mobile_page: Page, static_server: str):
        mobile_page.goto(static_server + "/help.html")
        imgs = mobile_page.locator("main img")
        for i in range(imgs.count()):
            img = imgs.nth(i)
            img.scroll_into_view_if_needed()
            mobile_page.wait_for_function("el => el.complete && el.naturalWidth > 0", arg=img.element_handle())
            assert "/help/m-" in img.evaluate("el => el.currentSrc")
        assert mobile_page.evaluate("document.documentElement.scrollWidth") <= 390
