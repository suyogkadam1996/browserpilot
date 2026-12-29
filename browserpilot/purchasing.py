"""The way of one purchase: a robot prepares, a person decides, a robot sends once.

THREE LEVELS OF HELP
  1. The script     fast and free; knows only the website as it was
  2. The AI robot   takes over when the script is lost because the website looks different
  3. A person       when the AI is lost too, or when the problem is not the website
                    (too expensive, too few in stock, already ordered)

This file connects the robots and the purchase book (purchases.py). The web app and the command
line use it, so the rules are the same everywhere.
"""

from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path

from browserpilot.ai import AIUnavailable, Ask
from browserpilot.pilot import Eyes, look_for_order_by_eye, prepare_by_eye, send_by_eye
from browserpilot.purchases import Book, NotPossible
from browserpilot.robot import Report, Supplier, look_for_order, prepare_order, send_order
from browserpilot.wanted import Wanted

# So long we wait before we believe that a missing order never arrived.
STILL_ON_ITS_WAY = timedelta(seconds=60)

GetAsk = Callable[[], Ask]  # connects to the AI, and only when it is needed


def prepare(book: Book, wanted: Wanted, supplier: Supplier, folder: Path,
            get_ask: GetAsk | None = None) -> tuple[int, Report]:
    """Ben asks. A robot fills everything in, and the result waits for a decision."""
    book.refuse_a_second(wanted.reference)
    report = prepare_order(wanted, supplier, folder)
    report, folder = _ai_takes_over(book, report, supplier, folder, get_ask,
                                    lambda where, eyes: prepare_by_eye(wanted, supplier, where, eyes))
    picture = folder / report.pictures[-1] if report.pictures else None
    number = book.add(wanted, report.page, picture.read_bytes() if picture else None, report.reason,
                      report.robot, report.notes)
    return number, report


def approve(book: Book, number: int, by: str) -> None:
    book.decide(number, True, by)


def reject(book: Book, number: int, by: str, reason: str) -> None:
    book.decide(number, False, by, reason)


def send(book: Book, number: int, supplier: Supplier, folder: Path, get_ask: GetAsk | None = None) -> Report:
    """Send an approved purchase. Afterwards its status says exactly what we know."""
    purchase = book.find(number)
    if purchase.status != "approved":
        raise NotPossible(f"Purchase {number} is '{purchase.status}', so it can't be sent.")

    def key() -> bool:
        return book.take_key(number)

    report = send_order(purchase.wanted, purchase.page, key, supplier, folder)
    report, _ = _ai_takes_over(book, report, supplier, folder, get_ask, lambda where, eyes: send_by_eye(
        purchase.wanted, purchase.page, key, supplier, where, eyes))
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


def check(book: Book, number: int, supplier: Supplier, folder: Path, get_ask: GetAsk | None = None) -> Report:
    """We don't know if an order arrived. Look at the supplier; never send again."""
    purchase = book.find(number)
    if purchase.status not in ("sending", "unclear"):
        raise NotPossible(f"Purchase {number} is '{purchase.status}', there is nothing to check.")
    if datetime.now(timezone.utc) - purchase.sent_at < STILL_ON_ITS_WAY:
        raise NotPossible("It was sent less than a minute ago and may still be on its way. Try again soon.")
    report = look_for_order(purchase.wanted, supplier, folder)
    report, _ = _ai_takes_over(book, report, supplier, folder, get_ask, lambda where, eyes: look_for_order_by_eye(
        purchase.wanted, supplier, where, eyes))
    if report.order_no:
        book.ordered(number, report.order_no)
    elif report.none_found:
        book.stopped(number, "The order never arrived at the supplier.")
    return report


def _ai_takes_over(book: Book, script: Report, supplier: Supplier, folder: Path, get_ask: GetAsk | None,
                   job: Callable[[Path, Eyes], Report]) -> tuple[Report, Path]:
    """Let the AI robot do the job, but only if the script is lost and has not clicked "order" yet."""
    if not script.lost or script.clicked or get_ask is None:
        return script, folder
    try:
        ask = get_ask()
    except AIUnavailable as problem:
        script.notes.append(f"The AI could not take over: {problem}")
        return script, folder
    eyes = Eyes(ask, way=book.way(supplier.memory))
    report = job(folder / "ai", eyes)
    if eyes.learned:
        book.remember_way(supplier.memory, eyes.learned)
    report.notes[:0] = [f'The script got stuck at "{script.stopped_at}", so the AI took over.', *script.notes]
    return report, folder / "ai"
