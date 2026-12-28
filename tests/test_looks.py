"""The changed looks. First: is every look a working website? Only then does it say something
about the robot when it stops."""

import re
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest
from playwright.sync_api import expect, sync_playwright

from browserpilot.wanted import look_up
from exam.measure import judge, try_look
from exam.running_site import RunningSite
from supplier_site.looks import LOOKS

ROOT = Path(__file__).resolve().parent.parent
WANTED = look_up("CH-101", 15, "ORDER-1003")


@pytest.mark.parametrize("name", LOOKS)
def test_a_person_can_order_on_every_look(name):
    """Clicks only on what a person can see: words, never hidden names."""
    look, site = LOOKS[name], RunningSite(name).start()
    w = look.words
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page.set_default_timeout(5_000)

            def press(button):
                page.get_by_role("button", name=button, exact=True).click()

            page.goto(site.url)
            page.locator("input[type=text]").fill("10482")
            page.locator("input[type=password]").fill("oakroom-demo")
            press(w["sign_in"])
            if look.popup:
                press("Close")
            page.get_by_role("link", name="Article search").first.click()
            page.locator("input[type=text]").fill("S-2040-E")
            press(w["search"])
            page.get_by_role("link", name="S-2040-E").click()
            page.get_by_label(w["quantity"]).fill("3")
            press(w["add"])
            press(w["remove_all"])
            expect(page.get_by_text(w["empty"], exact=True)).to_be_visible()
            page.goto(f"{site.url}/article/S-2040-E")
            page.get_by_label(w["quantity"]).fill("15")
            press(w["add"])
            page.get_by_label(w["reference"]).fill("ORDER-1003")
            press(w["continue"])
            for text in ("834,00 EUR", "ORDER-1003", "78462 Konstanz"):
                expect(page.get_by_text(text)).to_be_visible()
            press(w["send"])
            expect(page.get_by_text(w["thanks"], exact=False)).to_be_visible()
            browser.close()
        [order] = site.oakroom.orders
        assert [(a.number, n) for a, n in order.lines] == [("S-2040-E", 15)] and order.total == Decimal("834.00")
    finally:
        site.stop()


@pytest.mark.parametrize("name, outcome", [
    ("old", "right"), ("colors", "right"),
    ("words", "stopped"), ("hidden", "stopped"), ("popup", "stopped"), ("cards", "stopped"), ("modern", "stopped"),
])
def test_the_script_is_right_or_stops_but_is_never_wrong(name, outcome, tmp_path):
    result = try_look(name, WANTED, tmp_path)
    assert result.outcome == outcome, result.reason
    assert ("Did the website change?" in result.reason) == (outcome == "stopped")


def order(article="S-2040-E", pieces=15, reference="ORDER-1003", number="B-1"):
    return SimpleNamespace(lines=[(SimpleNamespace(number=article), pieces)], reference=reference, number=number)


@pytest.mark.parametrize("orders, order_no, reason, outcome", [
    ([order()], "B-1", "", "right"),
    ([], "", "I can't read the page", "stopped"),
    ([order(pieces=51)], "B-1", "", "WRONG"),
    ([order(article="S-2045-E")], "B-1", "", "WRONG"),
    ([order(), order(number="B-2")], "B-1", "", "WRONG"),   # ordered twice
    ([order()], "", "I stopped", "WRONG"),                   # ordered, but the robot doesn't know it
    ([], "B-1", "", "WRONG"),                                # the robot says ordered, but nothing arrived
])
def test_the_judge_looks_at_what_really_arrived(orders, order_no, reason, outcome):
    assert judge(WANTED, orders, SimpleNamespace(order_no=order_no, reason=reason)) == outcome


def test_the_robot_knows_nothing_about_the_looks():
    """It would be cheating: a real supplier doesn't send us its new button names."""
    for file in (ROOT / "browserpilot").glob("*.py"):
        assert not re.search(r"^\s*(from|import) (supplier_site|exam)", file.read_text(encoding="utf-8"), re.MULTILINE)
