"""Approval, and sending exactly once: real browser, real website, real database."""

from datetime import timedelta
from decimal import Decimal

import psycopg
import pytest

from browserpilot import purchasing
from browserpilot.purchases import Book, NotPossible, connect
from browserpilot.robot import Robot, Stopped, Supplier
from browserpilot.wanted import look_up
from supplier_site.site import Order

WANTED = look_up("CH-101", 15, "ORDER-1003")


@pytest.fixture
def waiting(book, supplier, tmp_path):
    """A prepared purchase that waits for Nina."""
    number, _ = purchasing.prepare(book, WANTED, supplier, tmp_path / "prepare")
    return number


def a_minute_later(book, number):
    book.conn.execute("UPDATE purchases SET sent_at = sent_at - %s WHERE id = %s", [timedelta(minutes=2), number])


# --- The normal way --------------------------------------------------------------------

def test_prepared_approved_and_ordered_once(site, supplier, book, waiting, tmp_path):
    assert book.find(waiting).status == "waiting" and site.oakroom.orders == []
    assert book.picture(waiting).startswith(b"\x89PNG")

    purchasing.approve(book, waiting, "Nina")
    purchasing.send(book, waiting, supplier, tmp_path)

    purchase, [order] = book.find(waiting), site.oakroom.orders
    assert (purchase.status, purchase.order_no, purchase.decided_by) == ("ordered", order.number, "Nina")
    assert [(a.number, n) for a, n in order.lines] == [("S-2040-E", 15)]
    assert (order.reference, order.total) == ("ORDER-1003", purchase.page.total)
    assert site.oakroom.basket == {}


def test_what_was_approved_is_saved_to_the_cent(book, waiting):
    page = book.find(waiting).page
    assert (page.total, page.lines[0].price) == (Decimal("834.00"), Decimal("52.40"))


# --- Nothing without a person ------------------------------------------------------------

def test_without_approval_nothing_is_sent(site, supplier, book, waiting, tmp_path):
    with pytest.raises(NotPossible, match="waiting"):
        purchasing.send(book, waiting, supplier, tmp_path)
    assert book.take_key(waiting) is False
    assert site.oakroom.orders == []


@pytest.mark.parametrize("status", ["approved", "sending", "ordered"])
def test_the_database_refuses_an_order_without_approval(book, waiting, status):
    with pytest.raises(psycopg.errors.CheckViolation):
        book.conn.execute("UPDATE purchases SET status = %s, order_no = 'B-1' WHERE id = %s", [status, waiting])


def test_rejected_is_final_but_can_be_prepared_again(site, supplier, book, waiting, tmp_path):
    purchasing.reject(book, waiting, "Nina", "too expensive")
    with pytest.raises(NotPossible):
        purchasing.approve(book, waiting, "Nina")
    number, _ = purchasing.prepare(book, WANTED, supplier, tmp_path)
    assert number != waiting and book.find(number).status == "waiting"


def test_a_stopped_preparation_cannot_be_approved(site, supplier, book, tmp_path):
    number, _ = purchasing.prepare(book, look_up("CH-103", 10, "ORDER-1004"), supplier, tmp_path)
    assert book.find(number).status == "stopped" and "only 9" in book.find(number).reason
    with pytest.raises(NotPossible):
        purchasing.approve(book, number, "Nina")


# --- Never twice -------------------------------------------------------------------------

def test_sending_again_is_refused(site, supplier, book, waiting, tmp_path):
    purchasing.approve(book, waiting, "Nina")
    purchasing.send(book, waiting, supplier, tmp_path)
    with pytest.raises(NotPossible, match="ordered"):
        purchasing.send(book, waiting, supplier, tmp_path)
    assert len(site.oakroom.orders) == 1


def test_two_programs_at_the_same_time_get_one_key(book, waiting, database_url):
    purchasing.approve(book, waiting, "Nina")
    with connect(database_url) as other:
        assert [Book(other).take_key(waiting), book.take_key(waiting)] == [True, False]


def test_the_robot_does_not_click_without_the_key(site, supplier, book, waiting, tmp_path, monkeypatch):
    purchasing.approve(book, waiting, "Nina")
    monkeypatch.setattr(book, "take_key", lambda number: False)  # somebody else was faster
    report = purchasing.send(book, waiting, supplier, tmp_path)
    assert not report.clicked and site.oakroom.orders == []


def test_the_same_need_twice_is_refused(book, waiting, supplier, tmp_path):
    with pytest.raises(NotPossible, match="already exists"):
        purchasing.prepare(book, WANTED, supplier, tmp_path)
    with pytest.raises(NotPossible, match="already exists"):  # also when both were prepared at the same time
        book.add(WANTED, None, None, "")


def test_ben_already_ordered_it_by_hand(site, supplier, book, waiting, tmp_path):
    purchasing.approve(book, waiting, "Nina")
    article = site.articles["S-2040-E"]
    site.oakroom.orders.append(Order("B-1", "ORDER-1003", [(article, 15)], Decimal("834.00"), None))
    purchasing.send(book, waiting, supplier, tmp_path)
    assert book.find(waiting).status == "stopped" and "already has an order" in book.find(waiting).reason
    assert len(site.oakroom.orders) == 1


# --- Something changed or broke --------------------------------------------------------------

def test_a_new_price_needs_a_new_approval(site, supplier, book, waiting, tmp_path):
    purchasing.approve(book, waiting, "Nina")
    site.articles["S-2040-E"].price = Decimal("57.64")  # still below our limit of 60
    purchasing.send(book, waiting, supplier, tmp_path)
    purchase = book.find(waiting)
    assert purchase.status == "stopped" and "at 52.40 -> 15 x S-2040-E at 57.64" in purchase.reason
    assert site.oakroom.orders == [] and site.oakroom.basket == {}


def test_the_website_is_off_before_sending(site, supplier, book, waiting, tmp_path):
    purchasing.approve(book, waiting, "Nina")
    report = purchasing.send(book, waiting, Supplier("http://localhost:9", "10482", "x"), tmp_path / "1")
    assert "Is it running?" in report.reason and book.find(waiting).status == "approved"
    purchasing.send(book, waiting, supplier, tmp_path / "2")  # the approval is still good
    assert book.find(waiting).status == "ordered"


def test_the_order_arrives_but_the_answer_gets_lost(site, supplier, book, waiting, tmp_path):
    purchasing.approve(book, waiting, "Nina")
    site.app.state.lose_answers = True
    report = purchasing.send(book, waiting, supplier, tmp_path)
    assert "not clear" in report.notes[0]
    assert book.find(waiting).status == "ordered" and len(site.oakroom.orders) == 1


def test_we_cannot_even_look_and_check_later(site, supplier, book, waiting, tmp_path, monkeypatch):
    purchasing.approve(book, waiting, "Nina")
    with monkeypatch.context() as patch:
        def off(robot):
            raise Stopped("I can't open the website. Is it running?")
        patch.setattr(Robot, "find_my_order", off)
        purchasing.send(book, waiting, supplier, tmp_path / "1")
    assert book.find(waiting).status == "unclear"
    with pytest.raises(NotPossible, match="less than a minute"):
        purchasing.check(book, waiting, supplier, tmp_path / "2")
    a_minute_later(book, waiting)
    purchasing.check(book, waiting, supplier, tmp_path / "3")
    assert book.find(waiting).order_no == site.oakroom.orders[0].number and len(site.oakroom.orders) == 1


def test_a_crash_after_taking_the_key(site, supplier, book, waiting, tmp_path):
    """The order never left. We find that out by looking, not by sending again."""
    purchasing.approve(book, waiting, "Nina")
    assert book.take_key(waiting)  # and then the computer goes off
    with pytest.raises(NotPossible):
        purchasing.send(book, waiting, supplier, tmp_path)
    a_minute_later(book, waiting)
    purchasing.check(book, waiting, supplier, tmp_path)
    assert book.find(waiting).status == "stopped" and "never arrived" in book.find(waiting).reason
    purchasing.prepare(book, WANTED, supplier, tmp_path / "again")  # needs a new approval


def test_check_does_not_give_up_when_the_website_is_off(site, book, waiting, tmp_path):
    purchasing.approve(book, waiting, "Nina")
    book.take_key(waiting)
    a_minute_later(book, waiting)
    purchasing.check(book, waiting, Supplier("http://localhost:9", "10482", "x"), tmp_path)
    assert book.find(waiting).status == "sending"
