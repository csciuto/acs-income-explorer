"""Coloring the dots by a group."""
from playwright.sync_api import Page, expect


# ---------------------------------------------------------------------------
# Color mode
# ---------------------------------------------------------------------------

class TestColorMode:
    def test_default_color_mode_passive_pct(self, page: Page):
        expect(page.locator("#group-select")).to_have_value("passive_pct")

    def test_switch_color_mode_updates_button(self, page: Page):
        page.select_option("#group-select", "work_status")
        expect(page.locator("#group-select")).to_have_value("work_status")
        assert "cm=work_status" in page.url

    def test_legend_has_items(self, page: Page):
        assert page.locator("#legend .legend-item").count() >= 2

    def test_legend_updates_with_color_mode(self, page: Page):
        page.select_option("#group-select", "educ")
        assert page.locator("#legend .legend-item").count() >= 5

    def test_pointing_at_a_legend_item_fades_the_other_groups(self, page: Page):
        item = page.locator("#legend .legend-item[data-val='0']")
        faded = lambda sel: page.evaluate(f"""[...document.querySelectorAll("{sel}")]
            .filter(e => getComputedStyle(e).opacity < 0.2 && e.style.opacity).length""")
        item.hover()
        assert faded("#chart-svg circle") > 0
        page.mouse.move(5, 5)
        assert faded("#chart-svg circle") == 0
        page.locator(".view-btn[data-view='bars']").click()
        item.hover()
        assert faded("#chart-svg rect[data-g]") > 0
        assert faded("#chart-svg rect[data-g='0']") == 0
        page.mouse.move(5, 5)
        page.locator(".view-btn[data-view='ptile']").click()
        page.locator(".ps-btn[data-ps='group']").click()
        expect(page.locator("#pct-chart path[data-g='0']").first).to_be_visible()
        item.hover()
        assert faded("#pct-chart path[data-g]") > 0
        assert faded("#pct-chart path[data-g='0']") == 0

    def test_legend_always_has_topcode_entry(self, page: Page):
        expect(page.locator("#legend")).to_contain_text("Topcoded")

    def test_every_color_mode_has_filter_and_vice_versa(self, page: Page):
        # 'state' has checkbox UI (not f-state filter btns)
        SPECIAL = {'region'}  # regions are places, chosen in Place
        color_modes = {
            o.get_attribute("value")
            for o in page.locator("#group-select option").all()
            if o.get_attribute("value") not in SPECIAL
        }
        filter_dims = {
            el.get_attribute("id").removeprefix("f-")
            for el in page.locator("[id^='f-']").all()
            if el.get_attribute("id").removeprefix("f-") not in SPECIAL
        }
        assert color_modes == filter_dims, (
            f"color-only: {color_modes - filter_dims}, "
            f"filter-only: {filter_dims - color_modes}"
        )

    def test_color_by_age_shows_8_buckets(self, page: Page):
        page.select_option("#group-select", "age_bucket")
        assert page.locator("#legend .legend-item").count() == 9

    def test_color_by_sex_shows_two_entries(self, page: Page):
        page.select_option("#group-select", "sex")
        assert page.locator("#legend .legend-item").count() == 3

    def test_color_by_sex_labels(self, page: Page):
        page.select_option("#group-select", "sex")
        text = page.locator("#legend").text_content()
        assert "Male" in text and "Female" in text

    def test_legend_click_filters_by_color_mode(self, page: Page):
        page.locator("#legend .legend-item").first.click()
        assert page.locator("#active-chips .chip").count() == 1

    def test_legend_click_clears_when_already_exclusive(self, page: Page):
        page.locator("#legend .legend-item").first.click()
        assert page.locator("#active-chips .chip").count() == 1
        page.locator("#legend .legend-item").first.click()
        assert page.locator("#active-chips .chip").count() == 0

    def test_color_by_housing_shows_entries(self, page: Page):
        page.select_option("#group-select", "housing")
        assert page.locator("#legend .legend-item").count() >= 4

    def test_color_by_roommates_shows_3_entries(self, page: Page):
        page.select_option("#group-select", "has_roommate")
        assert page.locator("#legend .legend-item").count() == 3

    def test_color_by_passive_pct_shows_6_entries(self, page: Page):
        page.select_option("#group-select", "passive_pct")
        assert page.locator("#legend .legend-item").count() == 6

    def test_color_by_earner_count_shows_5_entries(self, page: Page):
        page.select_option("#group-select", "earner_count")
        assert page.locator("#legend .legend-item").count() == 5

    def test_color_by_passive_source_shows_6_entries(self, page: Page):
        page.select_option("#group-select", "passive_source")
        assert page.locator("#legend .legend-item").count() == 6

    def test_color_by_breadwinner_shows_6_entries(self, page: Page):
        page.select_option("#group-select", "breadwinner")
        assert page.locator("#legend .legend-item").count() == 6

    def test_color_mode_switch_preserves_dot_positions(self, page: Page):
        initial_cx = page.evaluate("""
            Array.from(document.querySelectorAll('#chart-svg circle'))
                .slice(0, 20).map(c => c.getAttribute('cx'))
        """)
        page.select_option("#group-select", "work_status")
        new_cx = page.evaluate("""
            Array.from(document.querySelectorAll('#chart-svg circle'))
                .slice(0, 20).map(c => c.getAttribute('cx'))
        """)
        assert initial_cx == new_cx, "Color mode switch must not reposition dots"

    def test_group_breakdown_always_visible(self, page: Page):
        # breakdown is in sidebar-stats, visible regardless of active tab
        expect(page.locator("#group-breakdown")).to_contain_text("Median")

    def test_group_breakdown_shows_count(self, page: Page):
        expect(page.locator("#group-breakdown")).to_contain_text("Households")

    def test_breakdown_visible_in_detail_tab(self, page: Page):
        page.locator(".stats-tab-btn[data-stats-tab='detail']").click()
        expect(page.locator("#stats-detail")).to_be_visible()
        expect(page.locator("#group-breakdown")).to_contain_text("Median")

    def test_breakdown_expand_toggle(self, page: Page):
        page.locator(".stats-tab-btn[data-stats-tab='detail']").click()
        btn = page.locator("#btn-expand-breakdown")
        expect(btn).to_contain_text("By group")
        expect(btn).to_contain_text("▾")
        btn.click()
        expect(btn).to_contain_text("▴")
