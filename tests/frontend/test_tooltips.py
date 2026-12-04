"""Tooltips on dots, bars and local areas; pinning a household."""
import re
import pytest
from playwright.sync_api import Page, expect


# ---------------------------------------------------------------------------
# Tooltip
# ---------------------------------------------------------------------------

class TestTooltip:
    def test_tooltip_hidden_initially(self, page: Page):
        expect(page.locator("#tooltip")).to_be_hidden()

    def test_tooltip_shows_on_hover(self, page: Page):
        page.locator("#chart-svg circle[pointer-events='all']").first.hover(force=True)
        expect(page.locator("#tooltip")).to_be_visible()

    def test_tooltip_contains_income(self, page: Page):
        page.locator("#chart-svg circle[pointer-events='all']").first.hover(force=True)
        expect(page.locator("#tooltip .tt-income")).to_contain_text("$")

    def test_tooltip_hides_on_mouse_away(self, page: Page):
        page.locator("#chart-svg circle[pointer-events='all']").first.hover(force=True)
        expect(page.locator("#tooltip")).to_be_visible()
        page.mouse.move(5, 5)
        expect(page.locator("#tooltip")).to_be_hidden()


# ---------------------------------------------------------------------------
# Bar hover tooltips
# ---------------------------------------------------------------------------

class TestBarTooltip:
    def _switch_to_bars(self, page: Page):
        page.locator(".view-btn[data-view='bars']").click()
        page.wait_for_timeout(300)

    def test_bar_tooltip_hidden_initially(self, page: Page):
        self._switch_to_bars(page)
        expect(page.locator("#tooltip")).to_be_hidden()

    def test_bar_tooltip_shows_on_hover(self, page: Page):
        self._switch_to_bars(page)
        page.locator("#chart-svg rect[style*='cursor']").first.hover(force=True)
        expect(page.locator("#tooltip")).to_be_visible()

    def test_bar_tooltip_contains_income_range(self, page: Page):
        self._switch_to_bars(page)
        page.locator("#chart-svg rect[style*='cursor']").first.hover(force=True)
        expect(page.locator("#tooltip .tt-income")).to_contain_text("$")

    def test_bar_tooltip_contains_dash_separator(self, page: Page):
        self._switch_to_bars(page)
        page.locator("#chart-svg rect[style*='cursor']").first.hover(force=True)
        expect(page.locator("#tooltip .tt-income")).to_contain_text("–")

    def test_bar_tooltip_contains_households(self, page: Page):
        self._switch_to_bars(page)
        page.locator("#chart-svg rect[style*='cursor']").first.hover(force=True)
        expect(page.locator("#tooltip")).to_contain_text("households")

    def test_bar_tooltip_contains_pct_of_band(self, page: Page):
        self._switch_to_bars(page)
        page.locator("#chart-svg rect[style*='cursor']").first.hover(force=True)
        expect(page.locator("#tooltip")).to_contain_text("% of band")

    def test_bar_tooltip_hides_on_mouse_away(self, page: Page):
        self._switch_to_bars(page)
        page.locator("#chart-svg rect[style*='cursor']").first.hover(force=True)
        expect(page.locator("#tooltip")).to_be_visible()
        page.mouse.move(5, 5)
        expect(page.locator("#tooltip")).to_be_hidden()

    def test_pct_view_tooltip_shows(self, page: Page):
        page.locator(".view-btn[data-view='bars']").click()
        page.locator(".bars-btn[data-view='pct']").click()
        page.wait_for_timeout(300)
        page.locator("#chart-svg rect[style*='cursor']").first.hover(force=True)
        expect(page.locator("#tooltip")).to_be_visible()
        expect(page.locator("#tooltip")).to_contain_text("% of band")


class TestLocalAreaTooltip:
    def test_tooltip_names_the_local_area(self, page: Page):
        page.goto(page.url.split("#")[0] + "#puma=2500611")
        page.reload()
        page.wait_for_selector("#loading", state="hidden")
        page.wait_for_function("document.querySelectorAll('#chart-svg circle').length > 20")
        page.locator("#chart-svg circle").nth(20).hover(force=True)  # dots overlap; any dot here is in Cambridge
        expect(page.locator("#tooltip")).to_contain_text("Cambridge, MA")


def _click_dot(page: Page, n: int = 0) -> int:
    """Click the n-th clickable dot via its own handler; returns its record index."""
    return page.evaluate("""(n) => {
      const c = [...document.querySelectorAll('#chart-svg circle:not(.pin-ring)')]
        .filter(c => c.getAttribute('pointer-events') === 'all')[n];
      const b = c.getBoundingClientRect();
      c.dispatchEvent(new MouseEvent('click', {bubbles: true, clientX: b.x, clientY: b.y}));
      return c.__data__.i;
    }""", n)


class TestPinnedHousehold:
    @pytest.fixture(autouse=True)
    def setup(self, app):
        pass

    def test_click_pins_full_record(self, page: Page):
        _click_dot(page)
        card = page.locator("#pin-card")
        expect(card).to_be_visible()
        for head in ("Income", "Household", "Householder", "Place", "Survey"):
            expect(card.locator("h4").filter(has_text=re.compile(f"^{head}$"))).to_have_count(1)
        expect(card).to_contain_text("Race/ethnicity")
        assert page.locator("#chart-svg .pin-ring").count() == 1

    def test_pin_survives_filters_in_dim_others(self, page: Page):
        i = _click_dot(page)
        page.locator(".tab-btn[data-tab='demo']").click()
        age = page.evaluate("(i) => currentCols().age_bucket[i]", i)
        other = 0 if age != 0 else 7
        page.locator(f'#f-age_bucket .f-btn[data-val="{other}"]').click()
        expect(page.locator("#pin-card")).to_be_visible()
        expect(page.locator("#pin-card .pin-status")).to_have_text("Filtered out by Age")
        page.locator(f'#f-age_bucket .f-btn[data-val="{age}"]').click()
        expect(page.locator("#pin-card .pin-status")).to_have_text("Matches")

    def test_pin_opens_household_tab(self, page: Page):
        expect(page.locator(".stats-tab-btn[data-stats-tab='household']")).not_to_have_class(re.compile(r"\bactive\b"))
        _click_dot(page)
        expect(page.locator(".stats-tab-btn[data-stats-tab='household']")).to_have_class(re.compile(r"\bactive\b"))

    def test_escape_and_close_unpin(self, page: Page):
        _click_dot(page)
        page.keyboard.press("Escape")
        expect(page.locator("#pin-card .pin-empty")).to_be_visible()
        assert page.locator("#chart-svg .pin-ring").count() == 0
        _click_dot(page)
        page.locator("#pin-card .pin-close").click()
        expect(page.locator("#pin-card .pin-empty")).to_be_visible()

    def test_unpins_when_household_leaves_chart(self, page: Page):
        i = _click_dot(page)
        age = page.evaluate("(i) => currentCols().age_bucket[i]", i)
        page.locator("#btn-showall").click()
        page.locator(".tab-btn[data-tab='demo']").click()
        page.locator(f'#f-age_bucket .f-btn[data-val="{0 if age != 0 else 7}"]').click()
        expect(page.locator("#pin-card .pin-empty")).to_be_visible()

    def test_bars_view_unpins(self, page: Page):
        _click_dot(page)
        page.locator(".view-btn[data-view='bars']").click()
        expect(page.locator("#pin-card .pin-empty")).to_be_visible()
