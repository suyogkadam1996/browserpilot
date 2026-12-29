"""The purchase book: everything the database remembers. All SQL is in this file.

    waiting ──approve──> approved ──key──> sending ──> ordered
       │                    │                 └──────> unclear ──check──> ordered or stopped
       └──reject──> rejected└──page changed──> stopped

Every change names the status it expects. If two people or two programs are faster than each
other, only the first one succeeds.
"""

import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Json

from browserpilot.checks import LastPage
from browserpilot.wanted import Wanted

TABLES = Path(__file__).resolve().parent.parent / "db"


class NotPossible(Exception):
    """This can't be done now. The text says why."""


@dataclass(frozen=True)
class Purchase:
    id: int
    wanted: Wanted
    status: str
    reason: str
    page: LastPage | None
    decided_by: str | None
    sent_at: datetime | None
    order_no: str | None
    robot: str            # "script" or "AI"
    notes: list[str]      # what a person should know before deciding


def connect(url: str | None = None) -> psycopg.Connection:
    url = url or os.environ.get("DATABASE_URL")
    if not url:
        raise NotPossible("DATABASE_URL is not set. Rebuild the container.")
    try:
        # autocommit: every change is saved at once, also when the program crashes right after it.
        return psycopg.connect(url, autocommit=True, row_factory=dict_row, connect_timeout=10)
    except psycopg.OperationalError as problem:
        raise NotPossible("Can't reach the database. Is it running?") from problem


def create_tables(conn: psycopg.Connection) -> None:
    for file in sorted(TABLES.glob("*.sql")):
        conn.execute(file.read_text(encoding="utf-8"))


class Book:
    """visitor: in the public demo, everybody has an own book. Otherwise it is empty."""

    def __init__(self, conn: psycopg.Connection, visitor: str = ""):
        self.conn, self.visitor = conn, visitor

    # --- Reading ------------------------------------------------------------------------

    def find(self, number: int) -> Purchase:
        row = self.conn.execute("SELECT * FROM purchases WHERE id = %s AND visitor = %s",
                                [number, self.visitor]).fetchone()
        if row is None:
            raise NotPossible(f"There is no purchase {number}.")
        return _purchase(row)

    def all(self) -> list[Purchase]:
        return [_purchase(row) for row in self.conn.execute(
            "SELECT * FROM purchases WHERE visitor = %s ORDER BY id", [self.visitor])]

    def picture(self, number: int) -> bytes | None:
        row = self.conn.execute("SELECT picture FROM purchases WHERE id = %s AND visitor = %s",
                                [number, self.visitor]).fetchone()
        return row and row["picture"]

    def refuse_a_second(self, reference: str) -> None:
        """Stop early if this need is already being bought. The index in the database is the real guard."""
        row = self.conn.execute(
            "SELECT id, status FROM purchases WHERE reference = %s AND visitor = %s "
            "AND status NOT IN ('stopped', 'rejected')", [reference, self.visitor]).fetchone()
        if row:
            raise NotPossible(f"Purchase {row['id']} already exists for {reference} ({row['status']}).")

    def way(self, site: str) -> list[dict]:
        """The way through this website that the AI found last time."""
        row = self.conn.execute("SELECT steps FROM ways WHERE site = %s", [site]).fetchone()
        return row["steps"] if row else []

    # --- Writing ------------------------------------------------------------------------

    def add(self, wanted: Wanted, page: LastPage | None, picture: bytes | None, reason: str,
            robot: str = "script", notes: list[str] | None = None) -> int:
        """Write down what the robot prepared. With a reason it is 'stopped', otherwise 'waiting'."""
        try:
            row = self.conn.execute(
                "INSERT INTO purchases (reference, wanted, status, reason, page, picture, robot, notes, visitor) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
                [wanted.reference, _json(wanted), "stopped" if reason else "waiting", reason,
                 page and _json(page), picture, robot, Json(notes or []), self.visitor]).fetchone()
        except psycopg.errors.UniqueViolation:
            self.refuse_a_second(wanted.reference)
            raise
        return row["id"]

    def remember_way(self, site: str, steps: list[dict]) -> None:
        self.conn.execute(
            "INSERT INTO ways (site, steps) VALUES (%s, %s) "
            "ON CONFLICT (site) DO UPDATE SET steps = excluded.steps, learned_at = now()", [site, Json(steps)])

    def decide(self, number: int, approved: bool, by: str, reason: str = "") -> None:
        self._change(number, "waiting", "approved" if approved else "rejected",
                     "decided_by = %s, decided_at = now(), reason = %s", [by, reason])

    def take_key(self, number: int) -> bool:
        """Give out the key for one single order. True only for the first who asks."""
        try:
            self._change(number, "approved", "sending", "sent_at = now(), reason = ''", [])
        except NotPossible:
            return False
        return True

    def ordered(self, number: int, order_no: str) -> None:
        self._change(number, ("sending", "unclear"), "ordered", "order_no = %s, reason = ''", [order_no])

    def unclear(self, number: int, reason: str) -> None:
        self._change(number, "sending", "unclear", "reason = %s", [reason])

    def stopped(self, number: int, reason: str) -> None:
        self._change(number, ("approved", "sending", "unclear"), "stopped", "reason = %s", [reason])

    def _change(self, number: int, expected: str | tuple, status: str, also: str, values: list) -> None:
        expected = [expected] if isinstance(expected, str) else list(expected)
        # `also` is always one of the fixed texts above, never something a user typed.
        done = self.conn.execute(
            f"UPDATE purchases SET status = %s, {also} "
            "WHERE id = %s AND visitor = %s AND status = ANY(%s) RETURNING id",
            [status, *values, number, self.visitor, expected]).fetchone()
        if not done:
            raise NotPossible(f"Purchase {number} is '{self.find(number).status}', so this is not possible.")


def _json(thing: Wanted | LastPage) -> Json:
    # Money is saved as text, so no cent gets lost by rounding.
    return Json(asdict(thing), dumps=lambda data: json.dumps(data, default=str))


def _purchase(row: dict) -> Purchase:
    wanted = Wanted(**{**row["wanted"], "max_price": Decimal(row["wanted"]["max_price"])})
    return Purchase(row["id"], wanted, row["status"], row["reason"],
                    LastPage.from_data(row["page"]) if row["page"] else None,
                    row["decided_by"], row["sent_at"], row["order_no"], row["robot"], row["notes"])
