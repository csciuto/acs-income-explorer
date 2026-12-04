"""The page loads, its defaults, the footer and the headline."""
import pytest
from playwright.sync_api import Page, expect
from helpers import LOAD_TIMEOUT


# ---------------------------------------------------------------------------
# Page load
# ---------------------------------------------------------------------------

class TestPageLoad:
    def test_title(self, page: Page):
        expect(page).to_have_title("American Income Explorer")

    def test_header_year_range(self, page: Page):
        years = list(page.evaluate("srcInfo.years").values())
        expect(page.locator(".sub")).to_contain_text("American Community Survey")
        expect(page.locator(".sub")).to_contain_text(f"{years[0]}–{years[-1]}")

    def test_about_panel_year_range(self, page: Page):
        page.click("#btn-about")
        expect(page.locator("#chart-about")).to_contain_text(page.evaluate("srcInfo.about"))

    def test_dots_rendered(self, page: Page):
        assert page.locator("#chart-svg circle").count() > 100

    def test_stats_median_populated(self, page: Page):
        med = page.locator("#s-med")
        expect(med).not_to_have_text("—")
        assert "$" in med.text_content()

    def test_stats_mean_populated(self, page: Page):
        expect(page.locator("#s-mean")).not_to_have_text("—")

    def test_n_info_shows_record_count(self, page: Page):
        text = page.locator("#n-info").text_content()
        assert "surveyed" in text


# ---------------------------------------------------------------------------
# Default filter state
# ---------------------------------------------------------------------------

class TestDefaultFilters:
    def test_no_default_chips(self, page: Page):
        assert page.locator("#active-chips .chip").count() == 0

    def test_clear_all_removes_active_filters(self, page: Page):
        page.locator(".tab-btn[data-tab='demo']").click()
        page.locator("#f-sex .f-btn").first.click()
        assert page.locator("#active-chips .chip").count() == 1
        page.locator("#btn-clear").click()
        assert page.locator("#active-chips .chip").count() == 0


class TestNoErrors:
    def test_load_and_reload_without_page_errors(self, page: Page, static_server: str):
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(static_server + "/#metro_area=14460&cm=burden")
        page.reload()
        page.wait_for_selector("#loading", state="hidden")
        page.wait_for_timeout(500)
        assert errors == []


class TestContact:
    @pytest.mark.parametrize("path", ["/", "/help.html"])
    def test_contact_and_projects_link(self, page: Page, static_server: str, path: str):
        page.goto(static_server + path)
        expect(page.get_by_text("corey.sciuto+aie@gmail.com").first).to_be_attached()
        expect(page.locator('a[href="https://corey.sciu.to/projects/"]').first).to_be_attached()


# ── The headline before the households ────────────────────────────────────────


class TestHeadlineFirst:
    """The statistics show as soon as the small files arrive; only the chart waits for the households."""

    def _open_holding_households(self, page, static_server, hash_=""):
        held = {}

        def hold(route):
            held["route"] = route          # the 4.8 MB download: not answered until the test lets it go

        page.route("**/national.arrow*", hold)
        page.goto("about:blank")           # the fixture already opened the app: leave it, so this is a fresh load
        page.goto(static_server + hash_)
        page.wait_for_selector("#loading.over-chart", timeout=LOAD_TIMEOUT)
        return held

    def test_headline_numbers_show_while_households_load(self, page, static_server):
        held = self._open_holding_households(page, static_server)
        # the answer is on screen
        assert page.inner_text("#place-title").startswith("United States")
        median = page.inner_text("#s-med")
        assert median.startswith("$") and "SE" in median
        assert page.inner_text("#s-mean").startswith("$")
        assert "surveyed" in page.inner_text("#n-info")
        # the chart is the only thing waiting, and says so
        assert page.is_visible("#loading")
        assert page.inner_text("#loading-msg") == "Loading households…"
        assert page.evaluate("document.getElementById('loading').parentElement.id") == "chart-wrap"
        # controls are off until there is data for them to act on
        for el in ("sidebar-body", "toolbar", "source-switch", "stats-tab-bar"):
            assert page.evaluate(f"document.getElementById('{el}').inert") is True, el
        # then the households arrive and everything comes alive, with the same numbers
        held["route"].continue_()
        page.wait_for_selector("#loading", state="hidden", timeout=LOAD_TIMEOUT)
        assert page.inner_text("#s-med") == median
        for el in ("sidebar-body", "toolbar", "source-switch", "stats-tab-bar"):
            assert page.evaluate(f"document.getElementById('{el}').inert") is False, el
        assert page.locator("#chart-wrap svg circle").count() > 100

    def test_headline_follows_the_link(self, page, static_server):
        # a state and one filter: still a precomputed slice, so its numbers show early too
        held = self._open_holding_households(page, static_server, "#states=25&educ=4")
        assert page.inner_text("#place-title").startswith("Massachusetts")
        early = page.inner_text("#s-med")
        assert early.startswith("$")
        held["route"].continue_()
        page.wait_for_selector("#loading", state="hidden", timeout=LOAD_TIMEOUT)
        assert page.inner_text("#s-med") == early

    def test_a_slice_with_no_precomputed_numbers_waits(self, page, static_server):
        # two values of one filter: computed from the households, so nothing is shown before they arrive
        held = self._open_holding_households(page, static_server, "#educ=3,4")
        assert page.inner_text("#s-med").strip() in ("", "—")
        held["route"].continue_()
        page.wait_for_selector("#loading", state="hidden", timeout=LOAD_TIMEOUT)
        assert page.inner_text("#s-med").startswith("$")

    def test_no_errors_while_waiting(self, page, static_server):
        errors = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        held = self._open_holding_households(page, static_server)
        page.set_viewport_size({"width": 900, "height": 700})      # a resize while waiting must not draw
        page.wait_for_timeout(300)
        held["route"].continue_()
        page.wait_for_selector("#loading", state="hidden", timeout=LOAD_TIMEOUT)
        assert errors == []


# ── Error bars on live views ──────────────────────────────────────────────────
