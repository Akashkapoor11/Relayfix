"""Five automated tasks in a local sandbox, with no human participants."""

import csv
import json
import os

from playwright.sync_api import expect, sync_playwright


def exercise(page):
    def button(name):
        return page.get_by_role("button", name=name).first

    def click(name):
        button(name).click()

    def download(name):
        with page.expect_download() as file:
            click(name)
        return file.value.path().read_bytes()

    def evidence(status):
        result = json.loads(download("Evidence"))
        assert result["status"] == status
        return result

    def check_csv(result, expected):
        rows = list(csv.reader(result["output"].splitlines(), strict=True))
        assert rows == [["id", "city", "qty"], expected], rows

    def passed(task):
        width = page.viewport_size["width"]
        assert page.evaluate("document.body.scrollWidth") <= width
        print(f"Usability PASS {width} {task}", flush=True)

    page.goto("http://127.0.0.1:8000/?demo=1")
    page.get_by_text("0 / 48 reviewed").wait_for()
    original = download("Download sample CSV")
    assert b"101;Pune;09" in original
    click("Investigate")
    page.get_by_text("Verified on a copy").first.wait_for()
    check_csv(evidence("Verified"), ["101", "Pune", "09"])
    assert download("Download sample CSV") == original
    passed("1 / repair on a copy and preserve the source")

    click("Review & publish")
    dialog = page.get_by_role("dialog")
    expect(dialog).to_be_visible()
    page.keyboard.press("Escape")
    expect(dialog).to_have_count(0)
    page.reload()
    click("Review & publish")
    click("Confirm publish")
    page.get_by_text("Source #101").first.wait_for()
    page.reload()
    click("Reuse it")
    click("Investigate")
    page.get_by_text("Recalled RF-01 from #101").first.wait_for()
    reused = evidence("Reused")
    assert reused["rule"]["source"] == 101
    check_csv(reused, ["102", "Kanpur", "09"])
    passed("2 / cancel, publish and reuse after reload")

    click("Catch a mismatch")
    click("Investigate")
    page.get_by_text("Fix withheld").first.wait_for()
    rejected = evidence("Escalated")
    assert rejected["recalled"] and rejected["output"] is None
    expect(button("Review & publish")).to_have_count(0)
    passed("3 / block publication of a mismatched repair")

    click("Test quoted fields")
    click("Review & publish")
    click("Confirm publish")
    click("Test on #107")
    click("Investigate")
    page.get_by_text("Reviewer #103 → Atlas #107").first.wait_for()
    corrected = evidence("Reused")
    assert corrected["rule"]["source"] == 103
    check_csv(corrected, ["107", "Pune, IN", "05"])
    passed("4 / transfer the correction without splitting the city")

    click("Performance")
    field = page.get_by_label("Synthetic CSV")
    field.fill("id;city;qty\n805;Indore;07")
    preview = page.locator(".sample pre")
    click("Test sample")
    expect(preview).to_contain_text("805,Indore,07")
    field.fill("id;city;qty\n805;Indore;")
    expect(preview).to_have_count(0)
    click("Test sample")
    page.get_by_text("No compatible rule. Send for review.").wait_for()
    expect(preview).to_have_count(0)
    field.fill("id;city;qty\n805;Indore;06")
    click("Test sample")
    expect(preview).to_contain_text("805,Indore,06")
    passed("5 / clear stale output and recover from missing data")


if __name__ == "__main__":
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv("CHROME_BIN"))
        for width in (1280, 390):
            page = browser.new_page(viewport={"width": width, "height": 844})
            page.set_default_timeout(5000)
            exercise(page)
            page.close()
        browser.close()
