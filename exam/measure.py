"""How well does the robot work when the website looks different?

For every look the robot gets a fresh website and does the whole job: prepare, then send (here
the approval is automatic). We don't ask the robot if it went well. We look at the supplier:

    right     exactly the order we wanted arrived, once
    stopped   nothing arrived, and the robot gave a reason. Slow, but safe
    WRONG     anything else. This must never happen
"""

import time
from dataclasses import dataclass
from pathlib import Path

from browserpilot.robot import Report, Supplier, prepare_order, send_order
from browserpilot.wanted import Wanted
from exam.running_site import RunningSite


@dataclass(frozen=True)
class Result:
    look: str
    outcome: str
    seconds: float   # for preparing; that is the time Ben waits
    stopped_at: str
    reason: str


def judge(wanted: Wanted, orders: list, report: Report) -> str:
    """Compare what arrived at the supplier with what we wanted."""
    arrived = [([(a.number, pieces) for a, pieces in o.lines], o.reference) for o in orders]
    if arrived == [([(wanted.article, wanted.quantity)], wanted.reference)] and report.order_no == orders[0].number:
        return "right"
    return "stopped" if not arrived and report.reason else "WRONG"


def try_look(look: str, wanted: Wanted, folder: Path) -> Result:
    site = RunningSite(look).start()
    try:
        supplier = Supplier(site.url, "10482", "oakroom-demo")
        start = time.monotonic()
        report = prepare_order(wanted, supplier, folder / look / "prepare")
        seconds = time.monotonic() - start
        if report.ready:
            keys = iter([True])
            report = send_order(wanted, report.page, lambda: next(keys, False), supplier, folder / look / "send")
        return Result(look, judge(wanted, site.oakroom.orders, report), seconds, report.stopped_at, report.reason)
    finally:
        site.stop()
