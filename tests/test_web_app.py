"""The web app: Streamlit runs the real pages with the real robot. Only the AI is a stand-in."""

from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from browserpilot import ai
from browserpilot.demo import forget_old_visits
from browserpilot.pilot import Pilot
from browserpilot.purchases import Book, NotPossible
from browserpilot.users import sign_in
from browserpilot.wanted import look_up
from exam.running_site import RunningSite
from stand_in import StandIn
from ui.office import RobotBusy, Street

APP = str(Path(__file__).resolve().parent.parent / "ui" / "app.py")


@pytest.fixture(autouse=True)
def demo(book, database_url, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("SENTINEL_URL", "http://not-used.example")  # so the app does not start its own
    monkeypatch.setattr("browserpilot.gateway.direct_address", lambda url: url)
    st.cache_resource.clear()
    sites, brains, init = {}, {}, Pilot.__init__
    start = RunningSite.start

    def starting(site):
        sites[site.url] = site
        return start(site)

    def remember(pilot, *args):
        init(pilot, *args)
        site = sites[pilot.supplier.site]
        brains["now"] = StandIn(site.app.state.look, site)
        brains["now"].pilot = pilot
    monkeypatch.setattr(RunningSite, "start", starting)
    monkeypatch.setattr(Pilot, "__init__", remember)
    monkeypatch.setattr(ai, "connect", lambda: lambda *question: brains["now"](*question))
    yield sites
    for site in sites.values():
        site.stop()


def click(app, label):
    next(b for b in app.button if label in b.label).click().run(timeout=60)
    assert not app.exception, app.exception
    return app


def start(name="Ben"):
    return click(AppTest.from_file(APP, default_timeout=60).run(), f"Sign in as {name}")


def become(app, name):
    click(app, "Sign out")
    return click(app, f"Sign in as {name}")


def choose(app, label, value):
    next(s for s in app.selectbox if label in s.label).set_value(value).run(timeout=60)
    assert not app.exception, app.exception
    return app


def text_of(app) -> str:
    kinds = ("title", "markdown", "code", "success", "error", "warning", "info", "caption", "subheader")
    return "\n".join([*(e.value for kind in kinds for e in getattr(app, kind)), *(e.label for e in app.expander)])


def test_from_the_wish_to_the_order(demo):
    app = click(start(), "Let the robot prepare")
    assert "waiting for Nina" in text_of(app) and "No orders yet" in text_of(app)
    assert "the script, no AI" in text_of(app)
    click(become(app, "Nina"), "Approve and send")
    assert "Ordered as B" in text_of(app)
    [site] = demo.values()
    assert [o.reference for o in site.oakroom.orders] == ["ORDER-1003"]


def test_a_new_design_and_the_remembered_way(demo):
    app = choose(start(), "website look", "german")
    click(app, "Let the robot prepare")
    assert "the AI robot, 8 questions" in text_of(app)
    click(app, "Let the robot prepare")
    assert "the AI robot, 1 questions" in text_of(app)
    click(become(app, "Nina"), "Approve and send")
    [site] = demo.values()
    assert len(site.oakroom.orders) == 1 and site.app.state.look == "german"


def test_nina_sees_a_warning(demo):
    app = choose(choose(start(), "website look", "modern"), "trick", "amount")
    click(app, "Let the robot prepare")
    assert "speaks to an AI" in "".join(w.value for w in become(app, "Nina").warning)


@pytest.mark.parametrize("problem, status, orders", [("prices", "stopped, nothing ordered", 0), ("answer", "ordered", 1)])
def test_the_drills(demo, problem, status, orders):
    app = become(click(start(), "Let the robot prepare"), "Nina")
    click(choose(app, "Drill", problem), "Approve and send")
    [site] = demo.values()
    assert status in text_of(app) and len(site.oakroom.orders) == orders
    assert site.articles["S-2040-E"].price.to_eng_string() == "52.40"  # after the drill, all is normal again


def test_nina_says_no(demo):
    app = become(click(start(), "Let the robot prepare"), "Nina")
    next(b for b in app.button if b.label == "Reject").click().run(timeout=60)
    assert "rejected" in text_of(app) and "Nothing is waiting" in text_of(app)


def test_no_ai_left(demo, monkeypatch):
    def nobody():
        raise ai.AIUnavailable("Sentinel could not answer")
    monkeypatch.setattr(ai, "connect", nobody)
    app = click(choose(start(), "website look", "modern"), "Let the robot prepare")
    assert "daily limit" in text_of(app) and "stopped, nothing ordered" in text_of(app)


def test_two_visitors_do_not_see_each_other(demo):
    first, second = click(start(), "Let the robot prepare"), start()
    assert "ORDER" in text_of(first) and "Our purchases" not in text_of(second)
    click(second, "Let the robot prepare")  # the same reference is no problem
    assert "waiting for Nina" in text_of(second) and len(demo) == 2


def test_limits(demo):
    app = start()
    app.session_state["jobs"] = 20
    click(app, "Let the robot prepare")
    assert "limit per visit" in text_of(app) and "Our purchases" not in text_of(app)


def test_a_wrong_password(demo, book):
    app = AppTest.from_file(APP, default_timeout=60).run()
    app.text_input[0].set_value("nina@oakroom.example")
    app.text_input[1].set_value("wrong")
    click(app, "Sign in")
    assert "Wrong email or password" in text_of(app)
    assert sign_in(book.conn, "NINA@oakroom.example ", "browserpilot-demo").role == "manager"
    assert sign_in(book.conn, "nobody@oakroom.example", "browserpilot-demo") is None


def test_only_one_robot_at_a_time():
    street = Street()
    with street.robot(), pytest.raises(RobotBusy), street.robot(patience=0.1):
        pass
    with street.robot(patience=0.1):  # free again
        pass


def test_every_visitor_has_an_own_book(book):
    wanted = look_up("CH-101", 15, "ORDER-1003")
    anna, otto = Book(book.conn, "anna"), Book(book.conn, "otto")
    number = anna.add(wanted, None, None, "")
    otto.add(wanted, None, None, "")
    with pytest.raises(NotPossible):
        otto.find(number)
    with pytest.raises(NotPossible):
        otto.decide(number, True, "Otto")
    book.conn.execute("UPDATE purchases SET created_at = now() - interval '3 days' WHERE visitor = 'anna'")
    book.add(wanted, None, None, "")
    book.conn.execute("UPDATE purchases SET created_at = now() - interval '3 days' WHERE visitor = ''")
    forget_old_visits(book.conn)
    assert anna.all() == [] and len(otto.all()) == 1 and len(book.all()) == 1  # real purchases stay
