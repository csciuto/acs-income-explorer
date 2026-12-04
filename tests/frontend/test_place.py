"""Places: states, metros and local areas."""
from playwright.sync_api import Page, expect
from helpers import pick_place


class TestPlace:
    """One place at a time, found by search, shown with the larger areas containing it."""

    def test_search_labels_each_result_with_its_type(self, page: Page):
        page.fill("#place-search", "medford")
        results = page.locator("#place-results")
        expect(results).to_contain_text("Malden & Medford, MA")
        expect(results.locator(".place-item", has_text="Malden & Medford")).to_contain_text("Local area")
        expect(results.locator(".place-item", has_text="Medford, OR").first).to_contain_text("Metro area")

    def test_local_area_shows_its_metro_state_and_us(self, page: Page):
        pick_place(page, "malden", "Malden & Medford")
        expect(page.locator("#place-current")).to_contain_text("United States")
        expect(page.locator("#place-current")).to_contain_text("Massachusetts")
        expect(page.locator("#place-current")).to_contain_text("Boston-Cambridge-Newton")
        ctx = page.locator("#place-context tr")
        expect(ctx).to_have_count(4)
        for scope, row in (("metro=14460", 1), ("state=25", 2), ("national", 3)):
            med = page.evaluate(f"precomputed['{scope}'].med")
            expect(ctx.nth(row)).to_contain_text(f"${med:,}")

    def test_context_follows_the_filters(self, page: Page):
        page.goto(page.url.split("#")[0] + "#puma=2500609&housing=2")
        page.reload()
        page.wait_for_selector("#loading", state="hidden")
        med = page.evaluate("precomputed['state=25|house=2'].med")
        expect(page.locator("#place-context")).to_contain_text(f"${med:,}")

    def test_picking_another_place_replaces_it(self, page: Page):
        pick_place(page, "malden", "Malden & Medford")
        pick_place(page, "ohio", "Ohio")
        assert page.evaluate("currentPlace()") == {"level": "state", "code": 39}
        assert "puma" not in page.url and "states=39" in page.url

    def test_breadcrumb_and_context_jump_to_a_larger_area(self, page: Page):
        pick_place(page, "malden", "Malden & Medford")
        page.locator("#place-current button", has_text="Massachusetts").click()
        expect(page.locator("#place-title")).to_contain_text("Massachusetts")
        page.locator("#place-context button", has_text="Northeast").click()
        expect(page.locator("#place-title")).to_contain_text("Northeast")
        med = page.evaluate("precomputed['national|region=1'].med")
        expect(page.locator("#s-med")).to_contain_text(f"${med:,}")

    def test_old_link_with_several_places_keeps_the_most_specific(self, page: Page):
        page.goto(page.url.split("#")[0] + "#states=25,33&metro_area=14460")
        page.reload()
        page.wait_for_selector("#loading", state="hidden")
        assert page.evaluate("currentPlace()") == {"level": "metro", "code": 14460}

    def _cps(self, page: Page, hash_: str):
        page.goto(page.url.split("#")[0] + "#src=cps&" + hash_)
        page.reload()
        page.wait_for_selector("#loading", state="hidden")

    def test_cps_local_area_falls_back_to_its_metro(self, page: Page):
        self._cps(page, "puma=2500609")
        assert page.evaluate("currentPlace()") == {"level": "metro", "code": 14460}
        expect(page.locator("#place-note")).to_contain_text("No local areas in the CPS")
        med = page.evaluate("precomputed['metro=14460'].med")
        expect(page.locator("#s-med")).to_contain_text(f"${med:,}")

    def test_cps_small_metro_falls_back_to_its_state(self, page: Page):
        self._cps(page, "metro_area=32780")  # Medford, OR: too few CPS households
        assert page.evaluate("currentPlace()") == {"level": "state", "code": 41}
        expect(page.locator("#place-note")).to_contain_text("Too few CPS households in Medford, OR")

    def test_cps_search_offers_large_metros_but_no_local_areas(self, page: Page):
        self._cps(page, "")
        page.fill("#place-search", "boston")
        expect(page.locator(".place-item", has_text="Boston-Cambridge")).to_contain_text("Metro area")
        page.fill("#place-search", "malden")
        expect(page.locator("#place-results")).to_contain_text("No place matches")

    def test_area_type_is_a_household_filter(self, page: Page):
        assert page.locator("#tab-demo #f-city").count() == 1
        assert page.locator("#place-block #f-city").count() == 0
