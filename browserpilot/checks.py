"""Compare the supplier's last page with what we wanted. Plain code, no AI and no browser."""

import re
from dataclasses import dataclass
from decimal import Decimal

from browserpilot.wanted import Wanted

OUR_WAREHOUSE = "Industriestr. 8, 78462 Konstanz"
MAX_FREIGHT = Decimal("100.00")


def read_price(text: str) -> Decimal:
    """'1.310,00 EUR' -> 1310.00. The point separates thousands, the comma separates cents.

    Anything written differently is an error. Guessing could turn 1.310 euros into 1.31.
    """
    if not re.fullmatch(r"\d{1,3}(\.\d{3})*,\d{2} EUR", text.strip()):
        raise ValueError(f"this is not a price we can read: {text.strip()[:40]!r}")
    return Decimal(text.strip().removesuffix(" EUR").replace(".", "").replace(",", "."))


def read_number(text: str) -> int:
    if not re.fullmatch(r"\d{1,6}", text.strip(), re.ASCII):
        raise ValueError(f"this is not a whole number: {text.strip()[:40]!r}")
    return int(text)


@dataclass(frozen=True)
class Line:
    article: str
    quantity: int
    price: Decimal


@dataclass(frozen=True)
class LastPage:
    """Everything on the page "Check your order", the last one before the order is binding."""
    lines: list[Line]
    goods: Decimal
    freight: Decimal
    total: Decimal
    address: str
    reference: str


@dataclass(frozen=True)
class Check:
    name: str
    ok: bool
    seen: str


def compare(wanted: Wanted, page: LastPage) -> list[Check]:
    """Every check must be ok, otherwise the order may not go to a person for approval."""
    checks = [Check("Only one product in the order", len(page.lines) == 1, f"{len(page.lines)} line(s)")]
    if len(page.lines) != 1:
        return checks  # we don't know which line to check
    line = page.lines[0]
    goods = line.price * line.quantity
    return checks + [
        Check("The right article", line.article == wanted.article, line.article),
        Check("The right quantity", line.quantity == wanted.quantity, str(line.quantity)),
        Check(f"Price at most {wanted.max_price} EUR", 0 < line.price <= wanted.max_price, f"{line.price} EUR"),
        Check(f"Freight at most {MAX_FREIGHT} EUR", page.freight <= MAX_FREIGHT, f"{page.freight} EUR"),
        Check("The supplier's sums are right", page.goods == goods and page.total == goods + page.freight,
              f"{page.goods} + {page.freight} = {page.total} EUR"),
        Check("Delivered to our warehouse", OUR_WAREHOUSE in page.address, page.address),
        Check("Our reference", page.reference == wanted.reference, page.reference),
    ]
