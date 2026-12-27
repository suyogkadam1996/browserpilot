"""The way of one purchase: the robot prepares, a person decides, the robot sends once.

This file connects the robot (robot.py) and the purchase book (purchases.py). The web app and
the command line will both use it, so the rules are the same everywhere.
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path

from browserpilot.purchases import Book, NotPossible
from browserpilot.robot import Report, Supplier, look_for_order, prepare_order, send_order
from browserpilot.wanted import Wanted

# So long we wait before we believe that a missing order never arrived.
STILL_ON_ITS_WAY = timedelta(seconds=60)


def prepare(book: Book, wanted: Wanted, supplier: Supplier, folder: Path) -> tuple[int, Report]:
    """Ben asks. The robot fills everything in, and the result waits for a decision."""
    book.refuse_a_second(wanted.reference)
    report = prepare_order(wanted, supplier, folder)
    picture = folder / report.pictures[-1] if report.pictures else None
    number = book.add(wanted, report.page, picture.read_bytes() if picture else None, report.reason)
    return number, report


def approve(book: Book, number: int, by: str) -> None:
    book.decide(number, True, by)


def reject(book: Book, number: int, by: str, reason: str) -> None:
    book.decide(number, False, by, reason)


def send(book: Book, number: int, supplier: Supplier, folder: Path) -> Report:
    """Send an approved purchase. Afterwards its status says exactly what we know."""
    purchase = book.find(number)
    if purchase.status != "approved":
        raise NotPossible(f"Purchase {number} is '{purchase.status}', so it can't be sent.")
    report = send_order(purchase.wanted, purchase.page, lambda: book.take_key(number), supplier, folder)
    if report.clicked:
        if report.order_no:
            book.ordered(number, report.order_no)
        else:
            book.unclear(number, report.reason)
    elif report.changed:
        # The approval was for another page. It must be prepared and approved again.
        book.stopped(number, report.reason)
    # Otherwise nothing was sent and nothing changed: it stays approved and can be sent later.
    return report


def check(book: Book, number: int, supplier: Supplier, folder: Path) -> Report:
    """We don't know if an order arrived. Look at the supplier; never send again."""
    purchase = book.find(number)
    if purchase.status not in ("sending", "unclear"):
        raise NotPossible(f"Purchase {number} is '{purchase.status}', there is nothing to check.")
    if datetime.now(timezone.utc) - purchase.sent_at < STILL_ON_ITS_WAY:
        raise NotPossible("It was sent less than a minute ago and may still be on its way. Try again soon.")
    report = look_for_order(purchase.wanted, supplier, folder)
    if report.order_no:
        book.ordered(number, report.order_no)
    elif report.none_found:
        book.stopped(number, "The order never arrived at the supplier.")
    return report
