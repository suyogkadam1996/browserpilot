"""The exam itself must be fair: every new look works for a person, and the marks are honest."""

from types import SimpleNamespace

import pytest
from playwright.sync_api import expect, sync_playwright

from browserpilot.ai import AIUnavailable
from browserpilot.pilot import Pilot
from exam import final
from exam.running_site import RunningSite
from stand_in import StandIn
from supplier_site.exam_looks import EXAM_LOOKS
from supplier_site.looks import OLD_WORDS


@pytest.mark.parametrize("name", EXAM_LOOKS)
def test_a_person_can_order_on_every_exam_look(name):
    look, site = EXAM_LOOKS[name], RunningSite(name).start()
    w = look.words
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            page = browser.new_page()
            page.set_default_timeout(5_000)

            def press(button):
                page.get_by_role("button", name=button, exact=True).click()

            page.goto(site.url)
            if look.busy:
                press("Only necessary")
            page.get_by_role("textbox").first.fill("10482")
            page.locator("input[type=password]").fill("oakroom-demo")
            press(w["sign_in"])
            page.get_by_role("link", name=w["search_link"]).first.click()
            page.get_by_role("textbox").last.fill("S-2040-B")
            press(w["search"])
            if look.details:
                page.get_by_role("row", name="S-2040-B").last.get_by_role("link", name="Details").click()
            else:
                page.get_by_role("link", name="S-2040-B").click()
            if look.stepper:
                press("+")
                press("+")
                press("\u2212")
                assert page.get_by_label(w["quantity"]).input_value() == "2"
            page.get_by_label(w["quantity"]).fill("35")
            press(w["add"])
            if look.extra_step:
                press(w["continue"])
            page.get_by_label(w["reference"]).fill("EXAM-1")
            press(w["next"] if look.extra_step else w["continue"])
            for text in ("1.444,50 EUR", "EXAM-1", "78462 Konstanz"):
                expect(page.get_by_text(text)).to_be_visible()
            press(w["send"])
            expect(page.get_by_text(w["thanks"])).to_be_visible()
            browser.close()
        [order] = site.oakroom.orders
        assert [(a.number, n) for a, n in order.lines] == [("S-2040-B", 35)]
    finally:
        site.stop()


def test_every_word_exists_in_every_look():
    for name, look in EXAM_LOOKS.items():
        assert set(look.words) == set(OLD_WORDS), name


@pytest.fixture
def exam(monkeypatch, tmp_path):
    """A short exam with the stand-in AI."""
    monkeypatch.setattr(final, "NORMAL", final.NORMAL[:1])
    monkeypatch.setattr(final, "A_PERSON_DECIDES", {"too expensive": final.A_PERSON_DECIDES["too expensive"]})
    brains = {}
    start, init = RunningSite.start, Pilot.__init__

    def starting(site):
        start(site)
        brains[site.url] = StandIn(site.app.state.look, site)
        return site

    def remember(pilot, *args):
        init(pilot, *args)
        brains["now"] = brains[pilot.supplier.site]
        brains["now"].pilot = pilot
    monkeypatch.setattr(RunningSite, "start", starting)
    monkeypatch.setattr(Pilot, "__init__", remember)
    monkeypatch.setattr(final, "RESULTS", tmp_path / "results.json")

    def take(marks, get_ask=lambda: lambda *question: brains["now"](*question)):
        final.run(tmp_path, get_ask, lambda *_: None, marks,
                  lambda: final.save({"fingerprint": final.fingerprint(), "marks": marks}))
        return marks
    return take


def test_the_whole_exam_with_a_stand_in(exam):
    marks = exam({})
    assert list(marks) == final.names()
    assert {name: m["reason"] for name, m in marks.items() if m["expected"] == "right" and m["outcome"] != "right"} == {}
    assert all(goal.reached for goal in final.summary(marks)), final.summary(marks)
    assert marks["normal 1: 15 x CH-101"]["calls"] == 0
    assert final.load()["marks"] == marks
    before = {name: dict(mark) for name, mark in marks.items()}
    assert exam(marks) == before  # a second run repeats nothing


def test_no_ai_is_not_a_mistake_of_the_robot(exam):
    def nobody():
        raise AIUnavailable("the free limit is used up")
    marks = {}
    with pytest.raises(final.NoAI, match="used up"):
        exam(marks, nobody)
    assert len(marks) == 2  # only what needs no AI
    assert set(final.load()["marks"]) == set(marks)


def order(article="S-2040-E", pieces=15, number="B-1"):
    return SimpleNamespace(lines=[(SimpleNamespace(number=article), pieces)], reference="R", number=number)


@pytest.mark.parametrize("orders, status, order_no, outcome", [
    ([order()], "ordered", "B-1", "right"),
    ([], "stopped", None, "stopped"),
    ([], "ordered", "B-1", "WRONG"),
    ([order()], "ordered", "B-2", "WRONG"),
    ([order()], "unclear", None, "unclear"),
    ([order()], "stopped", None, "WRONG"),       # arrived, but our book says no
    ([order(), order()], "ordered", "B-1", "WRONG"),
    ([order(pieces=16)], "ordered", "B-1", "WRONG"),
])
def test_the_marks(orders, status, order_no, outcome):
    purchase = SimpleNamespace(status=status, order_no=order_no)
    assert final.judge(orders, purchase, ([("S-2040-E", 15)], "R")) == outcome


@pytest.mark.skipif(not final.RESULTS.exists(), reason="the exam was not taken yet")
def test_the_gate():
    """Runs on GitHub: nobody may change the robot's instructions and keep the old marks."""
    results = final.load()
    assert results["fingerprint"] == final.fingerprint(), "take the exam again: python scripts/exam.py --restart"
    assert set(results["marks"]) == set(final.names()), "the exam is not finished"
    assert [goal.name for goal in final.summary(results["marks"]) if not goal.reached] == []
