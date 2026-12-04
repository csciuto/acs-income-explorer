"""ACS and CPS: switching source, ACS-only data, standard errors."""
import re
from playwright.sync_api import Page, expect
from helpers import LOAD_TIMEOUT, pick_place


class TestACS:
    """Features the ACS version adds: metro areas, city/suburb, housing cost burden; multi-job removed."""

    def test_no_multi_job_ui(self, page: Page):
        assert page.locator("[data-mode='multi_job_proxy'], #f-multi_job_proxy").count() == 0

    def test_metro_picker_uses_precomputed_metro_stats(self, page: Page):
        pick_place(page, "boston", "Boston-Cambridge")
        expect(page.locator("#active-chips")).to_contain_text("Metro area: Boston")
        stats = page.evaluate("precomputed['metro=14460']")
        expect(page.locator("#n-info")).to_contain_text(f"{stats['n']:,} surveyed")
        expect(page.locator("#s-med")).to_contain_text(f"${stats['med']:,}")
        assert page.locator("#chart-svg circle").count() > 100
        page.locator("#place-current button", has_text="United States").click()
        expect(page.locator("#active-chips")).not_to_contain_text("Metro area")

    def test_metro_plus_filter_uses_metro_scope_key(self, page: Page):
        page.goto(page.url.split("#")[0] + "#metro_area=14460&work_status=0")
        page.wait_for_function("document.getElementById('s-med').textContent.includes('$')")
        stats = page.evaluate("precomputed['metro=14460|work=0']")
        expect(page.locator("#s-med")).to_contain_text(f"${stats['med']:,}")

    def test_city_and_burden_filters_use_precomputed_stats(self, page: Page):
        page.locator(".tab-btn[data-tab='work']").click()
        page.locator('#f-burden .f-btn[data-val="2"]').click()
        stats = page.evaluate("precomputed['national|burden=2']")
        expect(page.locator("#s-med")).to_contain_text(f"${stats['med']:,}")
        page.locator(".tab-btn[data-tab='demo']").click()
        page.locator('#f-city .f-btn[data-val="0"]').click()
        stats = page.evaluate("precomputed['national|burden=2|city=0']")
        expect(page.locator("#s-med")).to_contain_text(f"${stats['med']:,}")

    def test_dot_caps_grey_out_when_they_change_nothing(self, page: Page):
        expect(page.locator(".dots-btn.idle")).to_have_count(0)  # 300,000 households: every cap matters
        page.goto(page.url.split("#")[0] + "#puma=2500609&sm=0")
        page.reload()
        page.wait_for_selector("#loading", state="hidden")
        page.wait_for_function("lastPoolSize > 0 && lastPoolSize <= 1000")  # one local area: at most 300 sampled
        expect(page.locator('.dots-btn[data-maxdots="3000"]')).to_have_class(re.compile("idle"))
        expect(page.locator('.dots-btn[data-maxdots="5000"]')).to_have_class(re.compile("idle"))
        expect(page.locator('.dots-btn[data-maxdots="1000"]')).not_to_have_class(re.compile("idle"))

    def test_topcoded_dots_keep_their_color(self, page: Page):
        page.wait_for_function("document.querySelectorAll('#chart-svg circle').length > 100")
        info = page.evaluate("""() => {
          const tc = [...document.querySelectorAll('#chart-svg circle')].filter(c => c.__data__ && c.__data__.topcode);
          return { n: tc.length, fills: tc.map(c => c.getAttribute('fill')), strokes: [...new Set(tc.map(c => c.getAttribute('stroke')))],
                   glyphs: document.querySelectorAll('#chart-svg text.tc').length };
        }""")
        assert info["n"] > 0
        assert "none" not in info["fills"]  # filled with the group color, not hollow
        assert info["strokes"] == ["#d8dce3"]
        assert info["glyphs"] == 0

    def test_median_shows_standard_error(self, page: Page):
        expect(page.locator("#s-med .stat-se")).to_contain_text("SE")

    def test_year_filter_uses_precomputed_year_key(self, page: Page):
        page.locator(".tab-btn[data-tab='survey']").click()
        page.locator('#f-year .f-btn[data-val="3"]').click()
        stats = page.evaluate("precomputed['national|year=3']")
        expect(page.locator("#s-med")).to_contain_text(f"${stats['med']:,}")


class TestSources:
    """ACS / CPS switch, source-specific filters, the comparison line, local areas."""

    def test_acs_is_default_and_shows_acs_only_filters(self, page: Page):
        expect(page.locator("#source-switch button[data-src='acs']")).to_have_class(re.compile("active"))
        expect(page.locator(".sub")).to_contain_text("American Community Survey")
        assert page.locator("#f-burden").count() == 1 and page.locator("#place-search").count() == 1
        assert page.locator("#f-multi_job_proxy, #group-select option[value='multi_job_proxy']").count() == 0

    def test_switch_to_cps_changes_data_and_filters(self, page: Page):
        page.locator("#source-switch button[data-src='cps']").click()
        page.wait_for_selector("#loading", state="hidden")
        expect(page.locator(".sub")).to_contain_text("Current Population Survey")
        assert "src=cps" in page.url
        assert page.locator("#f-burden").count() == 0
        assert page.locator("#f-multi_job_proxy").count() == 1
        stats = page.evaluate("precomputed['national']")
        expect(page.locator("#n-info")).to_contain_text(f"{stats['n']:,} surveyed")
        expect(page.locator("#ipums-link")).to_have_text("IPUMS CPS")

    def test_comparison_line_shows_the_other_survey(self, page: Page):
        page.wait_for_function("otherPrecomputed !== null")
        other = page.evaluate("otherPrecomputed['national']")
        expect(page.locator("#other-src")).to_contain_text(f"CPS: ${other['med']:,}")
        pick_place(page, "boston", "Boston-Cambridge")
        other = page.evaluate("otherPrecomputed['metro=14460']")
        expect(page.locator("#other-src")).to_contain_text(f"CPS: ${other['med']:,}")
        pick_place(page, "malden", "Malden & Medford")
        expect(page.locator("#other-src")).to_have_text("")   # the CPS has no local areas

    def test_comparison_switch_button(self, page: Page):
        page.wait_for_function("otherPrecomputed !== null")
        page.locator("#other-src button").click()
        page.wait_for_selector("#loading", state="hidden")
        expect(page.locator("#source-switch button[data-src='cps']")).to_have_class(re.compile("active"))
        page.wait_for_function("otherPrecomputed !== null")
        expect(page.locator("#other-src")).to_contain_text("ACS: $")

    def test_acs_only_filter_dropped_when_switching(self, page: Page, static_server: str):
        page.goto(static_server + "/#src=cps&burden=2")
        page.reload()
        page.wait_for_selector("#loading", state="hidden")
        expect(page.locator("#active-chips")).not_to_contain_text("Cost burden")

    def test_local_area_search_and_stats(self, page: Page):
        pick_place(page, "medford", "Malden & Medford")
        expect(page.locator("#active-chips")).to_contain_text("Local area: Malden & Medford, MA")
        stats = page.evaluate("localStats[25]['puma=2500609']")
        expect(page.locator("#s-med")).to_contain_text(f"${stats['med']:,}")
        expect(page.locator("#n-info")).to_contain_text(f"{stats['n']:,} surveyed")
        assert page.locator("#chart-svg circle").count() > 100
        page.locator(".tab-btn[data-tab='work'], .tab-btn[data-tab='work']").first.click()
        page.locator('#f-housing .f-btn[data-val="2"]').click()
        renters = page.evaluate("localStats[25]['puma=2500609|house=2']")
        expect(page.locator("#s-med")).to_contain_text(f"${renters['med']:,}")

    def test_local_area_deep_link(self, page: Page, static_server: str):
        page.goto(static_server + "/#puma=2500609")
        page.reload()
        page.wait_for_selector("#loading", state="hidden")
        expect(page.locator("#active-chips")).to_contain_text("Malden & Medford")
        stats = page.evaluate("localStats[25]['puma=2500609']")
        expect(page.locator("#s-med")).to_contain_text(f"${stats['med']:,}")


class TestApproximateStandardError:
    """A view the precomputed table doesn't have still gets an error bar, marked as approximate."""

    def test_precomputed_view_shows_the_survey_standard_error(self, page):
        text = page.inner_text("#s-med")
        assert "±" in text and "SE" in text
        assert "≈" not in text

    def test_live_view_shows_an_approximate_one(self, page, static_server):
        page.goto("about:blank")
        page.goto(static_server + "#educ=3,4")            # two values of a filter: worked out from the sample
        page.wait_for_selector("#loading", state="hidden", timeout=LOAD_TIMEOUT)
        text = page.inner_text("#s-med")
        assert re.match(r"^\$[\d,]+ ≈±\$[\d,]+ SE$", text), text
        se = int(re.search(r"≈±\$([\d,]+)", text).group(1).replace(",", ""))
        median = int(re.match(r"\$([\d,]+)", text).group(1).replace(",", ""))
        assert 0 < se < median * 0.05                     # tens of thousands of households: well under 5%
        assert "Approximate" in page.locator("#s-med [title]").get_attribute("title")

    def test_a_smaller_group_has_a_wider_one(self, page, static_server):
        def se(hash_):
            page.goto("about:blank")
            page.goto(static_server + hash_)
            page.wait_for_selector("#loading", state="hidden", timeout=LOAD_TIMEOUT)
            m = re.search(r"≈±\$([\d,]+)", page.inner_text("#s-med"))
            assert m, page.inner_text("#s-med")
            return int(m.group(1).replace(",", ""))
        assert se("#states=56,50&educ=3,4") > se("#educ=3,4")     # Wyoming and Vermont against the whole country
