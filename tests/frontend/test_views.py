"""The view toggle and the percentiles view."""
import re
from playwright.sync_api import Page, expect
from helpers import LOAD_TIMEOUT, pick_place


# ---------------------------------------------------------------------------
# View toggle (Dots / Bars / 100% / Percentiles)
# ---------------------------------------------------------------------------

class TestViewToggle:
    def test_three_chart_types(self, page: Page):
        assert page.locator(".view-btn").count() == 3

    def test_second_row_shows_only_the_charts_controls(self, page: Page):
        shown = lambda: {i for i in ["dots-toggle", "sample-toggle", "btn-brush", "bars-toggle", "pt-toggle", "ps-toggle"]
                         if page.locator(f"#{i}").is_visible()}
        assert shown() == {"dots-toggle", "sample-toggle", "btn-brush"}
        page.locator(".view-btn[data-view='bars']").click()
        assert shown() == {"bars-toggle", "btn-brush"}
        page.locator(".view-btn[data-view='ptile']").click()
        assert shown() == {"pt-toggle", "ps-toggle", "sample-toggle"}

    def test_leaving_percentiles_hides_its_chart(self, page: Page):
        page.locator(".view-btn[data-view='ptile']").click()
        expect(page.locator("#pct-chart")).to_be_visible()
        for view in ["dots", "bars"]:
            page.locator(".view-btn[data-view='ptile']").click()
            page.locator(f".view-btn[data-view='{view}']").click()
            expect(page.locator("#pct-view")).to_be_hidden()

    def test_bars_remembers_100_percent(self, page: Page):
        page.locator(".view-btn[data-view='bars']").click()
        page.locator(".bars-btn[data-view='pct']").click()
        page.locator(".view-btn[data-view='dots']").click()
        page.locator(".view-btn[data-view='bars']").click()
        expect(page.locator(".bars-btn[data-view='pct']")).to_have_class(re.compile(r"\bactive\b"))
        assert "v=pct" in page.url

    def test_old_100_percent_link_opens_bars(self, page: Page, static_server: str):
        page.goto(static_server + "#v=pct")
        page.reload()
        page.wait_for_selector("#loading", state="hidden", timeout=LOAD_TIMEOUT)
        expect(page.locator(".view-btn[data-view='bars']")).to_have_class(re.compile(r"\bactive\b"))
        expect(page.locator(".bars-btn[data-view='pct']")).to_have_class(re.compile(r"\bactive\b"))

    def test_dots_button_active_by_default(self, page: Page):
        expect(page.locator(".view-btn[data-view='dots']")).to_have_class(re.compile(r"\bactive\b"))

    def test_bars_view_renders_rects(self, page: Page):
        page.locator(".view-btn[data-view='bars']").click()
        page.wait_for_timeout(300)
        assert page.locator("#chart-svg rect").count() > 0
        assert page.locator("#chart-svg circle").count() == 0

    def test_pct_view_renders_rects(self, page: Page):
        page.locator(".view-btn[data-view='bars']").click()
        page.locator(".bars-btn[data-view='pct']").click()
        page.wait_for_timeout(300)
        assert page.locator("#chart-svg rect").count() > 0

    def test_switching_back_to_dots_renders_circles(self, page: Page):
        # Regression: switching bars→dots used updateDotOpacity() on empty SVG
        page.locator(".view-btn[data-view='bars']").click()
        page.wait_for_timeout(300)
        page.locator(".view-btn[data-view='dots']").click()
        page.wait_for_timeout(300)
        assert page.locator("#chart-svg circle").count() > 100

    def test_pct_then_back_to_dots(self, page: Page):
        page.locator(".view-btn[data-view='bars']").click()
        page.locator(".bars-btn[data-view='pct']").click()
        page.wait_for_timeout(300)
        page.locator(".view-btn[data-view='dots']").click()
        page.wait_for_timeout(300)
        assert page.locator("#chart-svg circle").count() > 100

    def test_color_mode_change_in_bars_rerenders(self, page: Page):
        page.locator(".view-btn[data-view='bars']").click()
        page.wait_for_timeout(300)
        rect_count_before = page.locator("#chart-svg rect").count()
        page.select_option("#group-select", "work_status")
        page.wait_for_timeout(300)
        rect_count_after = page.locator("#chart-svg rect").count()
        assert rect_count_after > 0, "Bars disappeared after color mode change"

    def test_bars_view_in_url(self, page: Page):
        page.locator(".view-btn[data-view='bars']").click()
        page.wait_for_timeout(300)
        assert "v=bars" in page.url

    def test_pct_view_in_url(self, page: Page):
        page.locator(".view-btn[data-view='bars']").click()
        page.locator(".bars-btn[data-view='pct']").click()
        page.wait_for_timeout(300)
        assert "v=pct" in page.url

    def test_dots_view_not_in_url(self, page: Page):
        # 'dots' is default — should not clutter URL
        assert "v=" not in page.url

    def test_view_restored_from_url(self, page: Page, static_server: str):
        page.goto(static_server + "#v=bars")
        page.wait_for_selector("#loading", state="hidden", timeout=LOAD_TIMEOUT)
        expect(page.locator(".view-btn[data-view='bars']")).to_have_class(re.compile(r"\bactive\b"))
        page.wait_for_timeout(300)
        assert page.locator("#chart-svg rect").count() > 0

    def test_bars_yaxis_shows_millions(self, page: Page):
        page.locator(".view-btn[data-view='bars']").click()
        page.wait_for_timeout(300)
        text = page.locator("#chart-svg").text_content()
        assert "M" in text

    def test_pct_yaxis_shows_percent(self, page: Page):
        page.locator(".view-btn[data-view='bars']").click()
        page.locator(".bars-btn[data-view='pct']").click()
        page.wait_for_timeout(300)
        text = page.locator("#chart-svg").text_content()
        assert "%" in text


# ---------------------------------------------------------------------------
# Percentiles view
# ---------------------------------------------------------------------------

def open_percentiles(page: Page):
    page.locator(".view-btn[data-view='ptile']").click()
    page.locator(".pt-btn[data-pt='table']").click()
    expect(page.locator(".pct-table")).to_be_visible()


def pct_row(page: Page, k: int):
    return page.locator(".pct-table tbody tr", has=page.locator("th", has_text=re.compile(rf"^P{k}\b")))


class TestPercentiles:
    def test_chart_by_default(self, page: Page):
        page.locator(".view-btn[data-view='ptile']").click()
        expect(page.locator("#pct-chart .pct-line").first).to_be_visible()
        expect(page.locator("#pct-chart .pct-label", has_text="P90 $")).to_be_visible()
        box = page.locator("#pct-chart .pct-hit").bounding_box()
        page.mouse.move(box["x"] + box["width"] * 89 / 98, box["y"] + box["height"] / 2)
        expect(page.locator("#tooltip")).to_contain_text("P90")
        expect(page.locator("#tooltip")).to_contain_text("P80")
        assert "pt=" not in page.url

    def test_by_group_one_line_per_group(self, page: Page, static_server: str):
        page.goto(static_server + "#v=ptile&ps=group&cm=age_bucket&age_bucket=2,6")
        page.reload()
        page.wait_for_selector("#loading", state="hidden", timeout=LOAD_TIMEOUT)
        solid = page.locator("#pct-chart .pct-line:not(.pct-ref):not(.pct-faint):not(.pct-line-cap)")
        expect(solid).to_have_count(2)
        expect(page.locator("#legend")).to_be_visible()
        expect(page.locator("#pct-view")).not_to_contain_text("≈")      # each age range is precomputed
        page.locator(".pt-btn[data-pt='table']").click()
        expect(page.locator(".pct-table thead th")).to_have_count(3)    # percentile, two ages
        page.locator(".ps-btn[data-ps='all']").click()
        expect(page.locator("#pct-view")).to_contain_text("≈")          # two ages pooled: from the sample

    def test_gray_reference_follows_dim_others(self, page: Page):
        page.locator(".view-btn[data-view='ptile']").click()
        expect(page.locator("#pct-chart .pct-line").first).to_be_visible()
        expect(page.locator("#pct-chart .pct-ref")).to_have_count(0)     # no filters: nothing to compare
        page.locator(".tab-btn[data-tab='demo']").click()
        page.locator('#f-educ .f-btn[data-val="4"]').click()
        expect(page.locator("#pct-chart .pct-ref").first).to_be_visible()
        page.locator("#btn-showall").click()
        expect(page.locator("#pct-chart .pct-ref")).to_have_count(0)

    def test_by_group_dim_others_keeps_every_group_faint(self, page: Page, static_server: str):
        page.goto(static_server + "#v=ptile&ps=group&cm=passive_pct")
        page.reload()
        page.wait_for_selector("#loading", state="hidden", timeout=LOAD_TIMEOUT)
        expect(page.locator("#pct-chart .pct-line").first).to_be_visible()
        expect(page.locator("#pct-chart .pct-faint")).to_have_count(0)    # no filters: nothing to compare
        h = page.locator("#pct-chart").bounding_box()["height"]
        page.locator(".tab-btn[data-tab='work']").click()
        page.locator('#f-passive_pct .f-btn[data-val="0"]').click()
        expect(page.locator("#pct-chart .pct-ref")).to_have_count(0)      # no gray line By group
        n_faint = page.evaluate("pctSeries().faint.length")
        assert n_faint == 5                                               # the four filtered out stay, faint
        assert page.evaluate("pctSeries().lines.length") == 1
        assert page.locator("#pct-chart").bounding_box()["height"] == h   # a new note doesn't resize the chart
        page.locator("#btn-showall").click()
        expect(page.locator("#pct-chart .pct-faint")).to_have_count(0)

    def test_table_choice_in_the_link(self, page: Page, static_server: str):
        open_percentiles(page)
        assert "pt=table" in page.url
        page.goto(static_server + "#v=ptile&pt=table")
        page.reload()
        page.wait_for_selector("#loading", state="hidden", timeout=LOAD_TIMEOUT)
        expect(page.locator(".pct-table")).to_be_visible()

    def test_table_from_the_full_survey(self, page: Page):
        open_percentiles(page)
        expect(page.locator("#chart-svg")).to_be_hidden()
        assert page.locator(".pct-table tbody tr").count() == 12
        median = page.locator("#s-med").text_content().split("±")[0].strip()
        expect(pct_row(page, 50)).to_contain_text(median)          # P50 is the stats box's median
        expect(pct_row(page, 90)).to_contain_text("±$")
        expect(page.locator("#pct-view")).not_to_contain_text("≈")
        assert "v=ptile" in page.url

    def test_follows_filters_and_place(self, page: Page):
        open_percentiles(page)
        before = pct_row(page, 50).text_content()
        page.locator(".tab-btn[data-tab='demo']").click()
        page.locator('#f-educ .f-btn[data-val="4"]').click()
        expect(pct_row(page, 50)).not_to_have_text(before)
        expect(page.locator("#pct-view")).not_to_contain_text("≈")      # one value of a filter: precomputed
        pick_place(page, "boston", "Boston-Cambridge")
        expect(page.locator("#pct-view")).not_to_contain_text("≈")

    def test_falls_back_to_the_sample_for_combinations_not_precomputed(self, page: Page):
        open_percentiles(page)
        page.locator(".tab-btn[data-tab='demo']").click()
        page.locator('#f-educ .f-btn[data-val="3"]').click()
        page.locator('#f-educ .f-btn[data-val="4"]').click()            # two values of one filter: live
        expect(page.locator(".pct-note").first).to_contain_text("chart's sample")
        expect(pct_row(page, 50)).to_contain_text("≈±$")

    def test_local_area_as_a_whole_is_precomputed(self, page: Page):
        pick_place(page, "malden", "Malden & Medford")
        open_percentiles(page)
        expect(page.locator("#pct-view")).not_to_contain_text("≈")

    def test_no_dot_count_or_caption(self, page: Page):
        open_percentiles(page)
        expect(page.locator("#chart-caption")).to_be_hidden()
        expect(page.locator("#dot-count")).to_have_text("")

    def test_back_to_dots(self, page: Page):
        open_percentiles(page)
        page.locator(".view-btn[data-view='dots']").click()
        expect(page.locator("#pct-view")).to_be_hidden()
        assert page.locator("#chart-svg circle").count() > 100

    def test_restored_from_url_and_cps(self, page: Page, static_server: str):
        page.goto(static_server + "#src=cps&v=ptile")
        page.wait_for_selector("#loading", state="hidden", timeout=LOAD_TIMEOUT)
        expect(page.locator("#pct-chart .pct-line").first).to_be_visible()
        expect(page.locator("#pct-view")).not_to_contain_text("≈")
