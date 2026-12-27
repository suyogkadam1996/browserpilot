"""What OakRoom wants to buy, as exact data. The robot gets this and nothing else."""

import csv
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

LIST = Path(__file__).resolve().parent.parent / "data" / "supplier_articles.csv"


@dataclass(frozen=True)
class Wanted:
    sku: str              # our own number, e.g. CH-101
    name: str
    article: str          # the supplier's number for the same chair
    quantity: int
    max_price: Decimal    # the highest price per piece we accept
    reference: str        # our note on the order, so we can find it again


def look_up(sku: str, quantity: int, reference: str) -> Wanted:
    """Our number -> the supplier's number and our price limit."""
    if not 1 <= quantity <= 500:
        raise ValueError("The quantity must be between 1 and 500.")
    if not reference.strip() or len(reference) > 30:  # the supplier's field holds 30 characters
        raise ValueError("The reference must have 1 to 30 characters.")
    with LIST.open(encoding="utf-8", newline="") as file:
        rows = {row["sku"]: row for row in csv.DictReader(file)}
    if sku not in rows:
        raise ValueError(f"We don't buy {sku} from this supplier. Known: {', '.join(rows)}.")
    row = rows[sku]
    return Wanted(sku, row["our_name"], row["article"], quantity, Decimal(row["max_price"]), reference.strip())
