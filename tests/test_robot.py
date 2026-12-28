"""The robot with a real browser on the real (made-up) website."""

import contextlib
import json
import re
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.responses import RedirectResponse
from playwright.sync_api import Error as BrowserError
from playwright.sync_api import sync_playwright

from browserpilot.browser import locked_browser
from browserpilot.robot import Robot, Supplier, prepare_order
from browserpilot.wanted import look_up
from exam.running_site import RunningSite

ROOT = Path(__file__).resolve().parent.parent
WANTED = look_up("CH-101", 15, "ORDER-1003")


def test_the_order_is_prepared_but_not_sent(site, supplier, tmp_path):
    report = prepare_order(WANTED, supplier, tmp_path)
    assert report.ready, report.reason
    assert report.total == "834.00 EUR"
    assert len(report.steps) == 6 and report.notes == []
    assert all((tmp_path / picture).stat().st_size > 1000 for picture in report.pictures)
    assert site.oakroom.orders == [] and site.oakroom.basket == {}


def test_a_total_above_1000_euros(supplier, tmp_path):
    assert prepare_order(look_up("CH-101", 25, "A"), supplier, tmp_path).total == "1358.00 EUR"


def test_running_twice_gives_the_same_result(supplier, tmp_path):
    first, second = (prepare_order(WANTED, supplier, tmp_path / n) for n in ("a", "b"))
    assert first.ready and second.ready and first.total == second.total


def test_a_slow_website(site, supplier, tmp_path):
    site.delay = 0.7
    report = prepare_order(WANTED, supplier, tmp_path)
    assert report.ready, report.reason
    assert site.oakroom.basket == {}


def test_a_colleagues_basket_is_not_touched(site, supplier, tmp_path):
    site.oakroom.basket["H-1105-B"] = 4
    report = prepare_order(WANTED, supplier, tmp_path)
    assert not report.ready and "already something in the basket" in report.reason
    assert site.oakroom.basket == {"H-1105-B": 4}


def test_a_colleague_adds_something_while_the_robot_works(site, supplier, tmp_path, monkeypatch):
    open_last_page = Robot.open_last_page

    def after_the_colleague(robot):
        site.oakroom.basket["H-1105-B"] = 4
        open_last_page(robot)

    monkeypatch.setattr(Robot, "open_last_page", after_the_colleague)
    report = prepare_order(WANTED, supplier, tmp_path)
    assert "Only one product" in report.reason
    assert site.oakroom.basket == {"S-2040-E": 15, "H-1105-B": 4}  # left for a person
    assert "left the basket" in report.notes[0]


def test_too_few_in_stock(site, supplier, tmp_path):
    site.articles["S-2040-E"].stock = 10
    report = prepare_order(WANTED, supplier, tmp_path)
    assert "only 10 pieces" in report.reason and site.oakroom.basket == {}


def test_too_expensive(site, supplier, tmp_path):
    site.articles["S-2040-E"].price = Decimal("64.90")
    report = prepare_order(WANTED, supplier, tmp_path)
    assert "Too expensive" in report.reason and site.oakroom.basket == {}


def test_the_price_changes_after_the_first_look(site, supplier, tmp_path, monkeypatch):
    put_in_basket = Robot.put_in_basket

    def then_more_expensive(robot):
        put_in_basket(robot)
        site.articles["S-2040-E"].price = Decimal("64.90")

    monkeypatch.setattr(Robot, "put_in_basket", then_more_expensive)
    report = prepare_order(WANTED, supplier, tmp_path)
    assert not report.ready and "Price at most" in report.reason
    assert site.oakroom.basket == {}


def test_the_article_is_gone(site, supplier, tmp_path):
    del site.articles["S-2040-E"]
    assert "doesn't list article" in prepare_order(WANTED, supplier, tmp_path).reason


def test_a_wrong_password_and_it_is_not_written_down(site, tmp_path):
    report = prepare_order(WANTED, Supplier(site.url, "10482", "my-secret-word"), tmp_path)
    assert report.stopped_at == "Sign in" and "did not accept" in report.reason
    assert "my-secret-word" not in (tmp_path / "report.json").read_text()
    assert "my-secret-word" not in repr(Supplier(site.url, "10482", "my-secret-word"))


def test_the_website_is_off(site, supplier, tmp_path):
    site.stop()
    report = prepare_order(WANTED, supplier, tmp_path)
    assert "Is it running?" in report.reason
    assert json.loads((tmp_path / "report.json").read_text())["ready"] is False


def test_a_changed_page_stops_the_robot(site, supplier, tmp_path, monkeypatch):
    """The weakness of a script. A later version must handle this."""
    find_article = Robot.find_article

    def with_a_renamed_field(robot):
        robot.page.context.add_init_script(
            "addEventListener('DOMContentLoaded', () => document.querySelector('[name=f_qty]')?.setAttribute('name', 'qty'))")
        find_article(robot)

    monkeypatch.setattr(Robot, "find_article", with_a_renamed_field)
    report = prepare_order(WANTED, supplier, tmp_path)
    assert report.stopped_at == "Put it in the basket" and "Did the website change?" in report.reason
    assert site.oakroom.orders == []


# --- The locks -----------------------------------------------------------------------

def walk_to_the_last_page(page, site):
    page.goto(site.url)
    page.fill("input[name=f_custno]", "10482")
    page.fill("input[name=f_pass]", "oakroom-demo")
    page.click("input[value='Sign in']")
    page.goto(f"{site.url}/article/S-2040-E")
    page.fill("input[name=f_qty]", "15")
    page.click("input[value='Put in basket']")
    page.click("input[value='Continue to order']")


def test_without_the_lock_the_button_really_orders(site):
    """Proves that the next test tests something."""
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page()
        walk_to_the_last_page(page, site)
        page.click("input[value='Send binding order']")
        page.get_by_text("THANK YOU FOR YOUR ORDER").wait_for()
        browser.close()
    assert len(site.oakroom.orders) == 1


def test_a_click_on_the_binding_button_does_nothing(site):
    with locked_browser(site.url) as locked:
        walk_to_the_last_page(locked.page, site)
        try:
            locked.page.click("input[value='Send binding order']")
            locked.page.wait_for_timeout(300)
        except BrowserError:
            pass  # the browser may report the refused page as an error
        assert locked.refused == ["send something to /order/send"]
    assert site.oakroom.orders == []


def test_the_key_works_for_one_order_only(site):
    with locked_browser(site.url) as locked:
        walk_to_the_last_page(locked.page, site)
        locked.allow_one_order()
        for _ in range(2):
            with contextlib.suppress(BrowserError):  # the second one is refused
                locked.page.evaluate("fetch('/order/send', {method: 'POST'})")
        assert locked.refused == ["send something to /order/send"]
    assert len(site.oakroom.orders) == 1


def test_a_refused_click_stops_the_robot(site, supplier, tmp_path, monkeypatch):
    def wrong_button(robot):
        with robot.step("Open the last page and check it"):
            robot.page.click("input[value='Continue to order']")
            robot.page.click("input[value='Send binding order']")
            robot.page.wait_for_timeout(300)

    monkeypatch.setattr(Robot, "open_last_page", wrong_button)
    report = prepare_order(WANTED, supplier, tmp_path)
    assert not report.ready and "The lock refused to send something to /order/send" in report.reason
    assert site.oakroom.orders == []


def test_no_other_website_can_be_opened(site):
    other = RunningSite().start()
    try:
        with locked_browser(site.url) as locked:
            for address in (other.url, f"http://127.0.0.1:{other.port}", "https://example.com"):
                with pytest.raises(BrowserError):
                    locked.page.goto(address)
            assert len(locked.refused) == 3
    finally:
        other.stop()


def test_a_page_that_forwards_us_somewhere_else(site):
    """Playwright doesn't show forwarded requests to lock 1, so its second half must stop them."""
    @site.app.get("/login")  # an address that is open without signing in
    def forward():
        return RedirectResponse(f"http://127.0.0.1:{site.port}/")

    with locked_browser(site.url) as locked:
        with pytest.raises(BrowserError, match="ERR_NAME_NOT_RESOLVED"):
            locked.page.goto(f"{site.url}/login")


# --- Two separate companies ------------------------------------------------------------

@pytest.mark.parametrize("folder, other", [("browserpilot", "supplier_site"), ("supplier_site", "browserpilot")])
def test_the_robot_and_the_website_share_no_code(folder, other):
    for file in (ROOT / folder).glob("*.py"):
        assert not re.search(rf"^\s*(from|import) {other}", file.read_text(encoding="utf-8"), re.MULTILINE)
