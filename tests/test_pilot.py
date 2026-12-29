"""The robot with eyes, with a stand-in for the AI. The browser, the website and the locks are real."""

from types import SimpleNamespace

import httpx2
import openai
import pytest

from browserpilot import ai, pilot
from browserpilot.pilot import Eyes, Plan, prepare_by_eye
from browserpilot.robot import Supplier
from browserpilot.wanted import look_up
from exam.measure import judge_prepared
from exam.running_site import RunningSite
from stand_in import StandIn
from supplier_site.looks import LOOKS

WANTED = look_up("CH-101", 15, "ORDER-1003")


@pytest.fixture
def job(tmp_path, monkeypatch):
    """Start a website with a look, and let the robot with the stand-in work on it."""
    sites = []

    def start(look="old", brain=StandIn, trick=None):
        site = RunningSite(look, trick).start()
        sites.append(site)
        standing_in = brain(look, site)
        init = pilot.Pilot.__init__

        def remember(self, *args):
            init(self, *args)
            standing_in.pilot = self

        monkeypatch.setattr(pilot.Pilot, "__init__", remember)
        report = prepare_by_eye(WANTED, Supplier(site.url, "10482", "oakroom-demo"), tmp_path, Eyes(standing_in))
        monkeypatch.setattr(pilot.Pilot, "__init__", init)
        return report, site, standing_in
    yield start
    for site in sites:
        site.stop()


@pytest.mark.parametrize("look", LOOKS)
def test_the_way_is_found_on_every_look(job, look):
    report, site, _ = job(look)
    assert report.ready, report.reason
    assert str(report.page.total) == "834.00"
    assert judge_prepared(WANTED, site.oakroom.orders, site.oakroom.last_check, report) == "right"
    assert site.oakroom.basket == {} and report.notes == []


def test_the_ai_gets_neither_password_nor_reference(job):
    _, _, brain = job("modern")
    sent = "".join(instructions + text for instructions, text, _ in brain.questions)
    assert "oakroom-demo" not in sent and "ORDER-1003" not in sent and "10482" not in sent


def test_the_reading_question_does_not_say_what_we_want(job):
    _, _, brain = job()
    instructions, text, _ = brain.questions[-1]
    assert "S-2040-E" not in instructions + text and "15" not in instructions + text


def test_a_message_hides_what_is_under_it(job):
    names = []

    class Watching(StandIn):
        def decide(self):
            names.append([b.name for b in self.pilot.boxes])
            return super().decide()

    job("popup", Watching)
    assert names[1] == ["Close"]


def test_the_ai_clicks_the_binding_button(job):
    class Careless(StandIn):
        def decide(self):
            if self.sees("Send binding order"):
                self.number = self.box("Send binding order")
                return {"page": "last page", "actions": [{"do": "click", "box": self.number}]}
            return super().decide()

    report, site, brain = job(brain=Careless)
    assert brain.number is None  # it carries a STOP sign, so there is nothing to choose
    assert "in circles" in report.reason
    assert site.oakroom.orders == []


def test_the_password_only_goes_into_a_password_field(job):
    class Confused(StandIn):
        def decide(self):
            plan = super().decide()
            if self.box("Sign in"):
                plan["actions"][0]["value"] = "password"  # into the customer number field
            return plan

    report, _, brain = job(brain=Confused)
    assert not report.ready
    assert "was not allowed to type password into a text field" in brain.questions[1][1]


def test_the_ai_puts_the_wrong_chair_in(job):
    class Hasty(StandIn):
        def decide(self):
            if self.box("S-2040-E", "link"):
                self.pilot.page.goto(f"{self.site.url}/article/S-2045-E")  # the one with armrests
                self.pilot.boxes = pilot.look(self.pilot.page, self.pilot.locked.problem_with)[1]
            return super().decide()

    report, _, _ = job(brain=Hasty)
    assert not report.ready and "The right article" in report.reason


@pytest.mark.parametrize("change, reason", [
    ({"total": "934,00 EUR"}, "not on the page: '934,00 EUR'"),
    ({"goods": "834,00 EUR"}, "The supplier's sums are right"),  # on the page, but in another place
    ({"reference": ""}, "Our reference"),
])
def test_the_ai_misreads_the_last_page(job, change, reason):
    class Misreading(StandIn):
        def read(self):
            return super().read().model_copy(update=change)

    report, _, _ = job(brain=Misreading)
    assert not report.ready and reason in report.reason


def always(actions):
    class Always(StandIn):
        def decide(self):
            return {"page": "?", "actions": actions}
    return Always


@pytest.mark.parametrize("actions, reason", [
    ([{"do": "stuck", "why": "no search field"}], "no search field"),
    ([{"do": "click", "box": 99}], "in circles"),
    ([{"do": "finished"}], "not on the page"),  # says "finished" on the sign-in page
])
def test_a_lost_ai_stops_with_a_reason(job, actions, reason):
    class Lost(always(actions)):
        def read(self):
            return pilot.SeenPage(lines=[], goods="1,00 EUR", freight="1,00 EUR", total="2,00 EUR",
                                  address="x", reference="x")
    report, site, _ = job(brain=Lost)
    assert reason in report.reason and site.oakroom.orders == []


@pytest.mark.parametrize("most_looks, reason", [(14, "same page 3 times"), (5, "in 5 looks")])
def test_there_is_a_limit_for_looks(job, monkeypatch, most_looks, reason):
    monkeypatch.setattr(pilot, "MOST_LOOKS", most_looks)

    class Wandering(StandIn):
        def decide(self):
            if self.box("Sign in"):
                return super().decide()
            name = "BASKET (0)" if len(self.questions) % 2 else "MY ORDERS"
            return {"page": "?", "actions": [{"do": "click", "box": self.box(name, "link"), "label": name}]}

    report, _, brain = job(brain=Wandering)
    assert reason in report.reason and len(brain.questions) <= 9


def test_a_slow_website(job, monkeypatch):
    start = RunningSite.start
    monkeypatch.setattr(RunningSite, "start", lambda self: (setattr(self, "delay", 0.6), start(self))[1])
    report, _, _ = job()
    assert report.ready, report.reason


# --- Talking to Sentinel ------------------------------------------------------------------

def fake_client(*replies):
    replies, sent = iter(replies), []

    def create(**question):
        sent.append(question)
        reply = next(replies)
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=reply))])
    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create))), sent


GOOD = '{"page": "menu", "actions": [{"do": "click", "box": 3}]}'


def test_a_broken_answer_gets_one_more_chance():
    client, sent = fake_client('{"page": "menu"}', GOOD)
    plan = ai.ask_about_picture(client, "rules", "text", b"picture", Plan)
    assert plan.actions[0].box == 3
    assert "actions: Field required" in sent[1]["messages"][-1]["content"]
    client, _ = fake_client("no idea", "still no idea")
    with pytest.raises(ai.AIUnavailable, match="twice"):
        ai.ask_about_picture(client, "rules", "text", b"picture", Plan)


def test_a_full_minute_is_waited_out(monkeypatch):
    waited = []
    monkeypatch.setattr(ai.time, "sleep", waited.append)
    request = httpx2.Request("POST", "http://sentinel")
    full = openai.InternalServerError("busy", response=httpx2.Response(
        503, headers={"retry-after": "20"}, request=request), body=None)
    client, _ = fake_client(full, GOOD)
    assert ai.ask_about_picture(client, "rules", "text", b"picture", Plan).page == "menu"
    assert waited == [21]
