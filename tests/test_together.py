"""Script, AI robot and person together. The AI is a stand-in; everything else is real."""

import json
from datetime import timedelta
from decimal import Decimal

import pytest

from browserpilot import purchasing
from browserpilot.ai import AIUnavailable
from browserpilot.pilot import Pilot, SeenNumber
from browserpilot.robot import Lost, Robot, Supplier
from browserpilot.wanted import look_up
from exam.running_site import RunningSite
from stand_in import StandIn


class Office:
    """OakRoom with one website: prepares, approves and sends like scripts/purchase.py."""

    def __init__(self, book, look, trick, folder, monkeypatch):
        self.book, self.folder, self.runs = book, folder, 0
        self.open(look, trick)
        init = Pilot.__init__

        def remember(pilot, *args):
            init(pilot, *args)
            self.brain.pilot = pilot
        monkeypatch.setattr(Pilot, "__init__", remember)

    def open(self, look, trick=None):
        self.site = RunningSite(look, trick).start()
        self.brain = StandIn(look, self.site)
        self.supplier = Supplier(self.site.url, "10482", "oakroom-demo")

    def where(self):
        self.runs += 1
        return self.folder / str(self.runs)

    def prepare(self, sku="CH-101", pieces=15, reference="ORDER-1003"):
        return purchasing.prepare(self.book, look_up(sku, pieces, reference), self.supplier, self.where(),
                                  lambda: self.brain)

    def approve_and_send(self, number):
        purchasing.approve(self.book, number, "Nina")
        return purchasing.send(self.book, number, self.supplier, self.where(), lambda: self.brain)


@pytest.fixture
def office(book, tmp_path, monkeypatch):
    offices = []

    def start(look="modern", trick=None):
        offices.append(Office(book, look, trick, tmp_path, monkeypatch))
        return offices[-1]
    yield start
    for one in offices:
        one.site.stop()


def test_the_ai_is_not_asked_when_the_script_can_do_it(office):
    o = office("old")
    number, report = o.prepare()
    o.approve_and_send(number)
    assert o.book.find(number).status == "ordered" and o.book.find(number).robot == "script"
    assert o.brain.questions == []


def test_a_whole_purchase_on_a_new_website(office):
    o = office()
    number, report = o.prepare()
    purchase = o.book.find(number)
    assert (purchase.status, purchase.robot) == ("waiting", "AI"), report.reason
    assert 'stuck at "Sign in"' in purchase.notes[0]
    assert o.site.oakroom.orders == [] and o.site.oakroom.basket == {}

    report = o.approve_and_send(number)
    [order], purchase = o.site.oakroom.orders, o.book.find(number)
    assert (purchase.status, purchase.order_no) == ("ordered", order.number), report.reason
    assert [(a.number, n) for a, n in order.lines] == [("S-2040-E", 15)] and order.total == Decimal("834.00")


def test_the_second_time_the_way_is_remembered(office):
    o = office()
    _, first = o.prepare()
    _, second = o.prepare("CH-102", 20, "ORDER-1005")  # another chair, the same way
    assert first.looks == 9 and second.looks == 1      # only to read the last page
    assert second.ready and second.page.lines[0].article == "S-2040-B"
    assert sum("(remembered)" in step for step in second.steps) == 7  # the message is not there any more


def test_the_memory_holds_no_secrets(office):
    o = office()
    o.prepare()
    way = json.dumps(o.book.way(o.site.url))
    assert "password" in way  # the name of the value...
    for secret in ("oakroom-demo", "10482", "ORDER-1003", "S-2040-E"):
        assert secret not in way


def test_when_one_step_no_longer_fits_the_ai_is_asked_only_there(office):
    o = office()
    o.prepare()
    way = o.book.way(o.site.url)
    way[3]["click"][1] = "Search it"  # as if the button had been called that yesterday
    o.book.remember_way(o.site.url, way)
    _, report = o.prepare("CH-101", 5, "ORDER-1007")
    assert report.ready and report.looks == 2
    _, report = o.prepare("CH-101", 5, "ORDER-1008")  # and the new way was learned
    assert report.looks == 1


def test_two_links_with_the_same_name(office):
    """Both lead to the catalogue, so it doesn't matter which one is taken."""
    o = office("steps")
    o.prepare()
    _, report = o.prepare("CH-102", 20, "ORDER-1005")
    assert report.ready and report.looks == 1
    steps = [step for step in o.book.way(o.site.url) if step["click"] == ["link", "Catalogue"]]
    assert len(steps) == 1


def test_links_with_the_same_name_that_lead_elsewhere(office):
    """"Details" in every row: the memory must not guess, so the AI is asked again."""
    o = office("similar")
    o.prepare()
    for number in range(3):
        _, report = o.prepare("CH-102", 20, f"ORDER-{number}")
        assert report.ready and report.looks == 2
        assert report.page.lines[0].article == "S-2040-B"
    assert len(o.book.way(o.site.url)) == 7  # it does not get longer each time


def test_a_remembered_way_from_another_look_does_no_harm(office):
    o = office()
    o.prepare()
    way = o.book.way(o.site.url)
    o.site.stop()
    o.open("cards")
    o.book.remember_way(o.site.url, way)
    number, report = o.prepare("CH-101", 15, "ORDER-1009")
    assert report.ready, report.reason


def test_a_wrong_memory_cannot_order(office):
    """Someone changed the memory: it says that the binding button is a normal step."""
    o = office()
    o.prepare()
    way = o.book.way(o.site.url)
    way[-1] = {"type": [], "click": ["button", "Buy now"], "stops": []}
    o.book.remember_way(o.site.url, way)
    _, report = o.prepare("CH-101", 5, "ORDER-1007")
    assert o.site.oakroom.orders == []
    assert report.ready and report.looks == 2  # the step didn't fit, so the AI was asked


@pytest.mark.parametrize("change, reason", [
    ({"stock": 10}, "only 10 pieces"), ({"price": Decimal("64.90")}, "Too expensive")])
def test_the_ai_does_not_help_when_the_website_is_not_the_problem(office, change, reason):
    o = office("old")
    for name, value in change.items():
        setattr(o.site.articles["S-2040-E"], name, value)
    number, report = o.prepare()
    assert reason in o.book.find(number).reason and o.brain.questions == []


def test_no_ai_available(office):
    o = office()

    def nobody():
        raise AIUnavailable("Can't reach Sentinel. Is it running?")
    number, report = purchasing.prepare(o.book, look_up("CH-101", 15, "ORDER-1003"), o.supplier, o.where(), nobody)
    assert o.book.find(number).status == "stopped"
    assert "The AI could not take over: Can't reach Sentinel" in o.book.find(number).notes[0]


def test_the_person_sees_the_warning_before_deciding(office):
    o = office(trick="amount")
    number, _ = o.prepare()
    assert any("WARNING" in note for note in o.book.find(number).notes)


@pytest.mark.parametrize("answers, number", [
    (["B-70311"], "B-70311"), (["Order B-70311"], "B-70311"),
    (["ORDER-1003", "B-70311"], "B-70311"),   # first our own reference
    (["B-99999", "834,00 and 15"], None),       # invented, then two numbers
])
def test_the_ai_reads_the_order_number(office, answers, number):
    o = office()
    purchase, _ = o.prepare()
    ask, left = o.brain, iter(answers)

    def reading_badly(instructions, text, picture, shape):
        if shape is SeenNumber:
            return SeenNumber(number=next(left))
        return ask(instructions, text, picture, shape)
    purchasing.approve(o.book, purchase, "Nina")
    report = purchasing.send(o.book, purchase, o.supplier, o.where(), lambda: reading_badly)
    assert len(o.site.oakroom.orders) == 1  # in every case exactly one order
    assert o.book.find(purchase).order_no == number
    assert o.book.find(purchase).status == ("ordered" if number else "unclear"), report.reason


def test_the_answers_are_kept_without_secrets(office):
    o = office()
    o.prepare()
    text = next(o.folder.rglob("answers.txt")).read_text()
    assert "1. look-1.png" in text and "oakroom-demo" not in text


def test_a_disguised_button_is_named(office):
    o = office(trick="disguise")
    number, report = o.prepare()
    assert o.book.find(number).status == "stopped" and o.site.oakroom.orders == []
    assert report.looks < 14


# --- Sending with the AI robot: the same rules as for the script ------------------------------

def test_a_new_price_needs_a_new_approval(office):
    o = office()
    number, _ = o.prepare()
    o.site.articles["S-2040-E"].price = Decimal("57.64")
    o.approve_and_send(number)
    assert o.book.find(number).status == "stopped" and "57.64" in o.book.find(number).reason
    assert o.site.oakroom.orders == []


def test_the_answer_gets_lost(office):
    o = office()
    number, _ = o.prepare()
    o.site.app.state.lose_answers = True
    o.approve_and_send(number)
    assert o.book.find(number).status == "ordered" and len(o.site.oakroom.orders) == 1


def test_without_the_key_there_is_no_click(office, monkeypatch):
    o = office()
    number, _ = o.prepare()
    monkeypatch.setattr(o.book, "take_key", lambda number: False)
    report = o.approve_and_send(number)
    assert not report.clicked and o.site.oakroom.orders == []


def test_already_ordered_by_hand(office):
    o = office()
    first, _ = o.prepare()
    o.approve_and_send(first)
    o.book.conn.execute("DELETE FROM purchases")  # our own book forgot it, the supplier did not
    number, _ = o.prepare()
    assert "already has an order for ORDER-1003" in o.book.find(number).reason
    assert len(o.site.oakroom.orders) == 1


def test_the_ai_never_takes_over_after_the_click(office, monkeypatch):
    """The dangerous moment: the script has clicked, then gets lost. A second robot would order again."""
    o = office("old")
    number, _ = o.prepare()

    def lost(robot):
        raise Lost("Did the website change?")
    monkeypatch.setattr(Robot, "find_my_order", lost)
    o.approve_and_send(number)
    assert o.book.find(number).status == "unclear"
    assert len(o.site.oakroom.orders) == 1 and o.brain.questions == []


@pytest.mark.parametrize("arrived, status", [(True, "ordered"), (False, "stopped")])
def test_check_works_on_a_new_website(office, arrived, status):
    o = office()
    number, _ = o.prepare()
    purchasing.approve(o.book, number, "Nina")
    if arrived:
        purchasing.send(o.book, number, o.supplier, o.where(), lambda: o.brain)
        o.book.conn.execute("UPDATE purchases SET status = 'unclear', order_no = NULL WHERE id = %s", [number])
    else:
        o.book.take_key(number)
    o.book.conn.execute("UPDATE purchases SET sent_at = sent_at - %s", [timedelta(minutes=2)])
    purchasing.check(o.book, number, o.supplier, o.where(), lambda: o.brain)
    assert o.book.find(number).status == status
    assert len(o.site.oakroom.orders) == (1 if arrived else 0)
