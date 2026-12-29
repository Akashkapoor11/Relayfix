import os
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

SHOTS = Path(tempfile.gettempdir())

with sync_playwright() as p:
    b = p.chromium.launch(
        executable_path=os.getenv("CHROME_BIN"), args=["--disable-gpu"], timeout=9000
    )
    for width in (1440, 390, 768, 320, 1024):
        page = b.new_page(viewport={"width": width, "height": 960})
        page.set_default_timeout(5000)
        page.goto("http://127.0.0.1:8000/")

        def click(label, page=page):
            page.get_by_role("button", name=label).first.click()

        page.locator(".totals").wait_for()
        assert page.locator(".totals > span").count() == 3
        assert all(x.is_visible() for x in page.locator(".totals > span").all())
        click("Pause motion")
        click("Resume motion")
        if width <= 760:
            click("Browse tickets")
        page.get_by_label("Search tickets").fill("Kanpur")
        assert page.locator(".tickets button").count() == 8
        page.get_by_label("Search tickets").fill("")
        if width <= 760:
            click("Browse tickets")
        with page.expect_download() as sample:
            click("Download sample CSV")
        assert "101;Pune;09" in sample.value.path().read_text()
        click("Investigate")
        click("Review & publish")
        page.keyboard.press("Escape")
        click("Review & publish")
        click("Confirm publish")
        page.get_by_text("Source #101").wait_for()
        click("Reuse it")
        click("Investigate")
        page.get_by_text("Recalled RF-01 from #101").wait_for()
        assert page.evaluate("document.body.scrollWidth") <= width
        page.screenshot(path=str(SHOTS / f"relay-{width}.png"), full_page=True)
        click("Compare with fresh diagnosis")
        page.get_by_text("Identical verified output").wait_for()
        assert page.evaluate("document.body.scrollWidth") <= width
        click("Catch a mismatch")
        click("Investigate")
        page.get_by_text("Fix withheld").wait_for()
        click("Compare with fresh diagnosis")
        page.get_by_text("Both withheld").wait_for()
        click("Test quoted fields")
        click("Review & publish")
        click("Confirm publish")
        click("Test on #107")
        click("Investigate")
        page.get_by_text("Recalled RF-02 from #103").wait_for()
        page.get_by_text("Reviewer #103 → Atlas #107").wait_for()
        click("Activity")
        page.locator("summary").filter(has_text="#103 · Escalated").click()
        assert (
            page.locator("details[open]")
            .get_by_text("Recalled RF-01 from #101")
            .is_visible()
        )
        with page.expect_download() as report:
            click("Export decisions")
        assert "Escalated" in report.value.path().read_text()
        click("Performance")
        page.locator(".pilot summary").click()
        pilot = page.locator(".pilot")
        pilot.get_by_text("Both runs escalated", exact=True).wait_for()
        click("Pilot #107")
        pilot.get_by_text("847", exact=True).wait_for()
        click("Pilot #102")
        pilot.get_by_text("759", exact=True).wait_for()
        assert pilot.locator("img").evaluate(
            "(el) => el.decode().then(() => el.naturalWidth > 0)"
        )
        assert page.evaluate("document.body.scrollWidth") <= width
        page.locator(".pilot summary").click()
        page.get_by_text("Results by issue family", exact=False).wait_for()
        with page.expect_download() as export:
            click("Export comparisons")
        import json

        trials = json.loads(export.value.path().read_text())["trials"]
        assert len(trials) == 2 and trials[0]["shared"]["status"] == "Escalated"
        with page.expect_download() as comparison:
            click("Export pairs")
        data = json.loads(comparison.value.path().read_text())
        assert len(data["pairs"]) == 2 and data["mode"] == "sandbox"
        assert data["withheld"] == 1 and data["missingSources"] == 0
        assert data["decisionCount"] == 5
        click("Test sample")
        page.get_by_text("RF-01 · Use a semicolon delimiter").first.wait_for()
        schema = page.get_by_role("checkbox", name="This import requires six-digit IDs")
        schema.check()
        page.get_by_label("Synthetic CSV").fill("id;city;qty\n42;Agra;03")
        assert schema.is_checked()
        click("Test sample")
        page.get_by_text("No compatible rule. Send for review.").wait_for()
        click("Ambiguous")
        click("Test sample")
        page.get_by_text("Multiple rules passed. Send for review.").wait_for()
        click("Run 96 checks")
        page.get_by_text("168 steps").wait_for()
        assert page.evaluate("document.body.scrollWidth") <= width
        if width == 1440:
            page.evaluate("window.scrollTo(0,0)")
            page.screenshot(path=str(SHOTS / "lab.png"))
        with page.expect_download() as d:
            click("CSV")
        assert len(d.value.path().read_text().splitlines()) == 97
        click("Fix library")
        click("RF-01")
        click("Retire from registry")
        click("Confirm retire")
        page.get_by_text("Retired. Run a new investigation", exact=False).wait_for()
        assert page.get_by_role("button", name="Review & publish").count() == 0
        click("Reuse it")
        page.get_by_text("Compare with fresh diagnosis").wait_for(state="hidden")
        assert page.get_by_text("Identical verified output").count() == 0
        click("Performance")
        with page.expect_download() as archived:
            click("Export comparisons")
        assert len(json.loads(archived.value.path().read_text())["trials"]) == 2
        click("Reset workspace")
        click("Confirm reset")
        page.get_by_text("0 / 48 reviewed").wait_for()
        print("Passed", width, flush=True)
        page.close()

    # Follow the README link as a new visitor before any investigations.
    page = b.new_page(viewport={"width": 390, "height": 844})
    page.set_default_timeout(5000)
    page.goto("http://127.0.0.1:8000/?demo=1&evidence=1")
    pilot = page.locator(".pilot[open]")
    pilot.get_by_text("Both runs escalated", exact=True).wait_for()
    pilot.get_by_text("Tokens -43.6%").wait_for()
    pilot.get_by_text("Server time -59.7%").wait_for()
    pilot.get_by_text("137,252 of 137,252 expected outcomes").wait_for()
    page.get_by_text("0 / 48 reviewed").wait_for()
    page.close()

    # Local fixture only. Do not call an external provider or send a reviewer key.
    page = b.new_page()

    def live_fixture(route):
        response = route.fetch()
        state = response.json()
        route.fulfill(
            response=response, json=dict(state, live=True, liveAvailable=True)
        )

    page.route("**/api/state", live_fixture)
    page.goto("http://127.0.0.1:8000/")
    access = page.get_by_role("button", name="Reviewer access")
    field = page.get_by_label("Reviewer key", exact=True)
    access.click()
    field.fill("fixture")
    page.get_by_role("button", name="Done").click()
    field.wait_for(state="hidden", timeout=4000)
    for cancel in ("Escape", "Cancel"):
        access.click()
        assert field.input_value() == "fixture"
        field.fill("discard")
        if cancel == "Escape":
            page.keyboard.press("Escape")
        else:
            page.get_by_role("button", name="Cancel").click()
        field.wait_for(state="hidden", timeout=4000)
    access.click()
    assert field.input_value() == "fixture"
    page.close()
    b.close()
