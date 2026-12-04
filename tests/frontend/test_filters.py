"""Filters, the state selector and the income range brush."""
import re
import pytest
from playwright.sync_api import Page, expect
from helpers import LOAD_TIMEOUT, pick_place


# ---------------------------------------------------------------------------
# Filter interactions
# ---------------------------------------------------------------------------

class TestFilters:
    @pytest.fixture(autouse=True)
    def go_to_demo_tab(self, page: Page):
        page.locator(".tab-btn[data-tab='demo']").click()

    def test_filter_button_toggles_active_class(self, page: Page):
        btn = page.locator("#f-sex .f-btn").first
        expect(btn).not_to_have_class(re.compile(r"\bactive\b"))
        btn.click()
        expect(btn).to_have_class(re.compile(r"\bactive\b"))
        btn.click()
        expect(btn).not_to_have_class(re.compile(r"\bactive\b"))

    def test_filter_button_adds_chip(self, page: Page):
        before = page.locator("#active-chips .chip").count()
        page.locator("#f-sex .f-btn").first.click()
        assert page.locator("#active-chips .chip").count() == before + 1

    def test_chip_click_removes_filter(self, page: Page):
        page.locator("#f-sex .f-btn").first.click()
        assert page.locator("#active-chips .chip").count() == 1
        page.locator("#active-chips .chip").first.click()
        assert page.locator("#active-chips .chip").count() == 0

    def test_clear_all_resets_to_defaults(self, page: Page):
        page.locator("#f-sex .f-btn").first.click()
        page.locator("#btn-clear").click()
        assert page.locator("#active-chips .chip").count() == 0
        expect(page.locator("#f-sex .f-btn").first).not_to_have_class(re.compile(r"\bactive\b"))

    def test_bachelors_filter_shows_dots(self, page: Page):
        page.locator('#f-educ .f-btn[data-val="3"]').click()
        assert page.locator("#chart-svg circle").count() > 0
        expect(page.locator("#n-info")).not_to_have_text("")

    def test_housing_filter_shows_dots(self, page: Page):
        page.locator(".tab-btn[data-tab='work']").click()
        page.locator('#f-housing .f-btn[data-val="2"]').click()
        assert page.locator("#chart-svg circle").count() > 0

    def test_nonmetro_filter_shows_dots(self, page: Page):
        page.locator(".tab-btn[data-tab='demo']").click()
        page.locator('#f-city .f-btn[data-val="2"]').click()
        assert page.locator("#chart-svg circle").count() > 0

    def test_state_filter_dims_non_state_dots(self, page: Page):
        # Selecting a state keeps all 3000 ghost dots but dims non-matching ones.
        # Kentucky (fips=21) has ~981 rows — well under 3000.
        pick_place(page, "Kentucky", "Kentucky")
        page.wait_for_timeout(400)
        total = page.locator("#chart-svg circle").count()
        active = page.locator("#chart-svg circle[pointer-events='all']").count()
        assert total == 3000
        assert active < 3000
        assert active > 0

    def test_first_click_sets_exclusive_filter(self, page: Page):
        page.locator("#f-age_bucket .f-btn").first.click()
        chips = page.locator("#active-chips .chip")
        assert chips.count() == 1
        expect(chips.first).to_contain_text("Age:")

    def test_second_click_clears_exclusive_filter(self, page: Page):
        btn = page.locator("#f-age_bucket .f-btn").first
        btn.click()
        assert page.locator("#active-chips .chip").count() == 1
        btn.click()
        assert page.locator("#active-chips .chip").count() == 0

    def test_multi_select_by_clicking_inactive_values(self, page: Page):
        btns = page.locator("#f-age_bucket .f-btn")
        btns.nth(0).click()
        btns.nth(1).click()
        assert page.locator("#active-chips .chip").count() == 2

    def test_click_active_in_multiselect_becomes_exclusive(self, page: Page):
        # {0, 1} → click 0 (active in multi) → {0} (exclusive)
        btns = page.locator("#f-age_bucket .f-btn")
        btns.nth(0).click()   # → {0}
        btns.nth(1).click()   # → {0, 1}
        assert page.locator("#active-chips .chip").count() == 2
        btns.nth(0).click()   # active in multi → exclusive → {0}
        assert page.locator("#active-chips .chip").count() == 1
        expect(page.locator("#active-chips .chip").first).to_contain_text("Age:")


# ---------------------------------------------------------------------------
# State selector
# ---------------------------------------------------------------------------

class TestStateSelector:
    def test_state_adds_chip_and_chip_returns_to_us(self, page: Page):
        pick_place(page, "Ohio", "Ohio")
        expect(page.locator("#active-chips")).to_contain_text("State: Ohio")
        page.locator("#active-chips .chip", has_text="State:").click()
        expect(page.locator("#place-title")).to_contain_text("United States")
        expect(page.locator("#active-chips")).not_to_contain_text("State:")

    def test_year_filter_buttons_exist(self, page: Page):
        page.locator(".tab-btn[data-tab='survey']").click()
        assert page.locator("#f-year .f-btn").count() == len(page.evaluate("srcInfo.years"))

    def test_color_by_year_shows_one_entry_per_year(self, page: Page):
        page.select_option("#group-select", "year")
        labels = page.locator("#legend .legend-item").all_text_contents()
        for y in page.evaluate("Object.values(srcInfo.years)"):
            assert any(y in l for l in labels), labels
        assert not any(l.strip() == "4" for l in labels), labels

    def test_dot_count_buttons_exist(self, page: Page):
        assert page.locator(".dots-btn").count() == 3

    def test_dot_count_default_is_3k(self, page: Page):
        assert page.locator(".dots-btn.active").get_attribute("data-maxdots") == "3000"

    def test_static_all_buttons_exist(self, page: Page):
        expect(page.locator("#btn-static")).to_have_text("Dim others")
        expect(page.locator("#btn-showall")).to_have_text("Matches only")

    def test_static_is_default_active(self, page: Page):
        expect(page.locator("#btn-static")).to_have_class(re.compile(r'\bactive\b'))
        expect(page.locator("#btn-showall")).not_to_have_class(re.compile(r'\bactive\b'))

    def test_dot_count_selector_changes_active(self, page: Page):
        page.locator(".dots-btn[data-maxdots='1000']").click()
        assert page.locator(".dots-btn.active").get_attribute("data-maxdots") == "1000"
        # switching back
        page.locator(".dots-btn[data-maxdots='3000']").click()
        assert page.locator(".dots-btn.active").get_attribute("data-maxdots") == "3000"

    def test_dots_stay_inside_chart_at_5k(self, page: Page):
        page.locator(".dots-btn[data-maxdots='5000']").click()
        page.wait_for_timeout(500)
        out = page.evaluate("""() => {
          const axis = document.querySelector('#chart-svg g').getBoundingClientRect();  // x axis sits at the chart's bottom
          const top = document.getElementById('chart-svg').getBoundingClientRect().top;
          return [...document.querySelectorAll('#chart-svg circle')].filter(c => {
            const b = c.getBoundingClientRect(); return b.top < top - 1 || b.bottom > axis.top + 10;
          }).length;
        }""")
        assert out == 0

    def test_all_mode_toggle(self, page: Page):
        page.locator("#btn-showall").click()
        expect(page.locator("#btn-showall")).to_have_class(re.compile(r'\bactive\b'))
        expect(page.locator("#btn-static")).not_to_have_class(re.compile(r'\bactive\b'))
        page.locator("#btn-static").click()
        expect(page.locator("#btn-static")).to_have_class(re.compile(r'\bactive\b'))

    def test_dot_count_display_shown_in_sample_mode(self, page: Page):
        # National unfiltered: 290k rows → 3k dots → counter should be visible
        count_text = page.locator("#dot-count").text_content()
        assert "of" in count_text and "households" in count_text

    def test_all_states_represented_in_subsample(self, page: Page):
        """Every state with ≥50 rows in the Arrow file must appear in the
        3000-dot subsample so selecting it produces visible dots."""
        missing = page.evaluate("""
            () => {
                const cols = nationalTable;
                const totalRows = cols.state.length;
                const stateTotals = {};
                for (let i = 0; i < totalRows; i++) {
                    const s = cols.state[i];
                    stateTotals[s] = (stateTotals[s] || 0) + 1;
                }
                const sampledStates = new Set(dotData.map(d => cols.state[d.i]));
                const missing = [];
                for (const [fipsStr, info] of Object.entries(codebook.states || {})) {
                    const fips = parseInt(fipsStr);
                    if ((stateTotals[fips] || 0) >= 50 && !sampledStates.has(fips)) {
                        missing.push(info.name);
                    }
                }
                return missing;
            }
        """)
        assert missing == [], f"States absent from 3000-dot subsample: {missing}"


# ---------------------------------------------------------------------------
# Brush range selection
# ---------------------------------------------------------------------------

class TestBrushRange:
    def _chart_bbox(self, page: Page):
        return page.locator("#chart-svg").bounding_box()

    def _drag_brush(self, page: Page, x_frac_lo: float, x_frac_hi: float):
        """Drag a brush selection across the given fraction of the chart width."""
        bb = self._chart_bbox(page)
        y = bb["y"] + bb["height"] / 2
        x0 = bb["x"] + bb["width"] * x_frac_lo
        x1 = bb["x"] + bb["width"] * x_frac_hi
        # Activate brush mode first
        page.locator("#btn-brush").click()
        page.mouse.move(x0, y)
        page.mouse.down()
        page.mouse.move(x1, y)
        page.mouse.up()

    def test_range_button_exists(self, page: Page):
        expect(page.locator("#btn-brush")).to_be_visible()

    def test_range_button_activates_on_click(self, page: Page):
        page.locator("#btn-brush").click()
        expect(page.locator("#btn-brush")).to_have_class(re.compile(r"active"))

    def test_brush_creates_chip(self, page: Page):
        self._drag_brush(page, 0.2, 0.5)
        chips = page.locator("#active-chips .chip")
        texts = [chips.nth(i).text_content() for i in range(chips.count())]
        assert any("Range" in t for t in texts), f"No Range chip found; chips: {texts}"

    def test_brush_shows_range_stats(self, page: Page):
        self._drag_brush(page, 0.2, 0.6)
        expect(page.locator("#brush-range-info")).to_be_visible()
        expect(page.locator("#brush-range-info")).to_contain_text("Households")
        expect(page.locator("#brush-range-info")).to_contain_text("%")

    def test_brush_switches_to_range_tab(self, page: Page):
        self._drag_brush(page, 0.2, 0.6)
        expect(page.locator(".stats-tab-btn[data-stats-tab='range']")).to_have_class(re.compile(r"active"))

    def test_brush_clear_switches_back_to_stats_tab(self, page: Page):
        self._drag_brush(page, 0.2, 0.6)
        page.locator("#active-chips .chip").filter(has_text="Range").click()
        expect(page.locator(".stats-tab-btn[data-stats-tab='summary']")).to_have_class(re.compile(r"active"))

    def test_brush_stats_show_dollar_values(self, page: Page):
        self._drag_brush(page, 0.2, 0.6)
        expect(page.locator("#brush-range-info")).to_contain_text("$")

    def test_brush_chip_clear_removes_stats(self, page: Page):
        self._drag_brush(page, 0.2, 0.6)
        expect(page.locator("#brush-range-info")).to_be_visible()
        page.locator("#active-chips .chip").filter(has_text="Range").click()
        expect(page.locator("#brush-range-info")).to_be_hidden()

    def test_clear_all_removes_brush(self, page: Page):
        self._drag_brush(page, 0.2, 0.6)
        expect(page.locator("#brush-range-info")).to_be_visible()
        page.locator("#btn-clear").click()
        expect(page.locator("#brush-range-info")).to_be_hidden()

    def test_brush_range_in_url(self, page: Page):
        self._drag_brush(page, 0.2, 0.6)
        url = page.url
        assert "brush_lo=" in url and "brush_hi=" in url, f"Brush not in URL: {url}"

    def test_brush_range_restores_from_url(self, page: Page, static_server: str):
        page.goto(static_server + "#brush_lo=50000&brush_hi=150000")
        page.wait_for_selector("#loading", state="hidden", timeout=LOAD_TIMEOUT)
        expect(page.locator("#brush-range-info")).to_be_visible()
        expect(page.locator("#brush-range-info")).to_contain_text("$50,000")

    def test_range_expand_button_hidden_without_range(self, page: Page):
        page.locator(".stats-tab-btn[data-stats-tab='range']").click()
        expect(page.locator("#btn-expand-range")).to_be_hidden()

    def test_range_expand_button_visible_after_brush(self, page: Page):
        self._drag_brush(page, 0.2, 0.6)
        expect(page.locator("#btn-expand-range")).to_be_visible()

    def test_range_expand_shows_breakdown(self, page: Page):
        self._drag_brush(page, 0.2, 0.6)
        expect(page.locator("#range-breakdown")).to_be_hidden()
        page.locator("#btn-expand-range").click()
        expect(page.locator("#range-breakdown")).to_be_visible()
        expect(page.locator("#range-breakdown")).to_contain_text("Median")

    def test_range_expand_button_toggles_label(self, page: Page):
        self._drag_brush(page, 0.2, 0.6)
        btn = page.locator("#btn-expand-range")
        expect(btn).to_contain_text("▾")
        btn.click()
        expect(btn).to_contain_text("▴")
