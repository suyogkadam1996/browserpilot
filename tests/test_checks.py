"""The rules without a browser."""

from dataclasses import replace
from decimal import Decimal

import pytest

from browserpilot.checks import LastPage, Line, compare, differences, read_number, read_price
from browserpilot.wanted import look_up

WANTED = look_up("CH-101", 15, "ORDER-1003")
GOOD = LastPage([Line("S-2040-E", 15, Decimal("52.40"))], Decimal("786.00"), Decimal("48.00"), Decimal("834.00"),
                "OakRoom Furniture, Warehouse 2, Industriestr. 8, 78462 Konstanz", "ORDER-1003")


def failed(page):
    return [c.name for c in compare(WANTED, page) if not c.ok]


@pytest.mark.parametrize("text, amount", [
    ("52,40 EUR", "52.40"), ("1.310,00 EUR", "1310.00"), ("1.234.567,89 EUR", "1234567.89"), (" 0,99 EUR ", "0.99"),
])
def test_german_prices_are_read_correctly(text, amount):
    assert read_price(text) == Decimal(amount)


@pytest.mark.parametrize("text", ["52.40 EUR", "1,310.00 EUR", "1310,00 EUR", "52,40", "52,40 USD", "-5,00 EUR", "", "ask us"])
def test_an_unusual_price_is_never_guessed(text):
    with pytest.raises(ValueError):
        read_price(text)


@pytest.mark.parametrize("text", ["", "-3", "1.000", "many", "²"])
def test_an_unusual_number_is_never_guessed(text):
    with pytest.raises(ValueError):
        read_number(text)


def test_a_correct_last_page_passes():
    assert failed(GOOD) == []


@pytest.mark.parametrize("change, name", [
    ({"lines": [Line("S-2045-E", 15, Decimal("52.40"))]}, "The right article"),
    ({"lines": [Line("S-2040-E", 51, Decimal("52.40"))]}, "The right quantity"),
    ({"lines": [Line("S-2040-E", 15, Decimal("60.01"))]}, "Price at most 60.00 EUR"),
    ({"lines": GOOD.lines * 2}, "Only one product in the order"),
    ({"lines": []}, "Only one product in the order"),
    ({"freight": Decimal("480.00")}, "Freight at most 100.00 EUR"),
    ({"total": Decimal("934.00")}, "The supplier's sums are right"),
    ({"address": "Somewhere else"}, "Delivered to our warehouse"),
    ({"reference": "ORDER-1002"}, "Our reference"),
])
def test_every_difference_is_found(change, name):
    assert name in failed(replace(GOOD, **change))


@pytest.mark.parametrize("sku, quantity, reference", [
    ("XX-999", 5, "A"), ("CH-101", 0, "A"), ("CH-101", 501, "A"), ("CH-101", 5, " "), ("CH-101", 5, "A" * 31),
])
def test_a_senseless_wish_is_refused_before_the_browser_starts(sku, quantity, reference):
    with pytest.raises(ValueError):
        look_up(sku, quantity, reference)


def test_a_change_after_the_approval_is_named():
    now = replace(GOOD, lines=[Line("S-2040-E", 15, Decimal("52.41"))])
    assert differences(GOOD, GOOD) == []
    assert differences(GOOD, now) == ["lines: 15 x S-2040-E at 52.40 -> 15 x S-2040-E at 52.41"]
